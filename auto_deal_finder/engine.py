"""
Auto Deal Finder - Main Application Engine
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict
from dataclasses import dataclass, field

from auto_deal_finder.config import get_settings
from auto_deal_finder.scrapers import get_scraper, get_all_scrapers
from auto_deal_finder.scrapers.base import CarAdData
from auto_deal_finder.market_comparison import MarketComparator, CombinedMarketData
from auto_deal_finder.deal_scoring import DealScorer, DealScoringResult, DealClassification, RiskLevel
from auto_deal_finder.notifications import TelegramNotifier
from auto_deal_finder.storage import (
    init_db, get_session, save_car_ad, mark_as_notified,
    save_price_history, save_market_comparison, save_deal_score,
    log_notification, log_scraper_run
)
from auto_deal_finder.logs import setup_logging


logger = logging.getLogger(__name__)


@dataclass
class ProcessingResult:
    """Result of processing cycle"""
    total_ads_processed: int = 0
    new_ads_found: int = 0
    deals_scored: int = 0
    good_deals_found: int = 0
    notifications_sent: int = 0
    errors: List[str] = field(default_factory=list)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    
    def duration_seconds(self) -> float:
        """Calculate duration"""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


class AutoDealFinder:
    """Main application engine for finding car deals"""
    
    def __init__(self):
        self.settings = get_settings()
        self.session = None
        self.market_comparator = MarketComparator()
        self.deal_scorer = DealScorer()
        self.notifier = TelegramNotifier()
        
        # In-memory cache for this session
        self._processed_ad_ids: set = set()
    
    def initialize(self):
        """Initialize the application"""
        # Setup logging
        setup_logging()
        
        # Initialize database
        init_db()
        
        # Get database session
        self.session = get_session()
        
        logger.info("Auto Deal Finder initialized")
    
    def run_cycle(self) -> ProcessingResult:
        """
        Run one complete processing cycle.
        
        Returns:
            ProcessingResult with statistics
        """
        result = ProcessingResult()
        
        logger.info("=" * 50)
        logger.info("Starting new processing cycle")
        logger.info("=" * 50)
        
        try:
            # Get all enabled scrapers
            scrapers = get_all_scrapers()
            
            if not scrapers:
                logger.warning("No scrapers enabled")
                result.errors.append("No scrapers enabled")
                return result
            
            # Process each source
            for scraper in scrapers:
                try:
                    self._process_source(scraper, result)
                except Exception as e:
                    error_msg = f"Error processing {scraper.config.name}: {e}"
                    logger.error(error_msg)
                    result.errors.append(error_msg)
            
            # Send daily digest if configured
            if self.settings.telegram.notify_daily_digest:
                self._check_and_send_digest(result)
            
        except Exception as e:
            logger.error(f"Error in processing cycle: {e}")
            result.errors.append(str(e))
        
        result.end_time = datetime.now()
        
        logger.info(
            f"Cycle complete: {result.total_ads_processed} ads, "
            f"{result.good_deals_found} good deals, "
            f"{result.notifications_sent} notifications, "
            f"duration: {result.duration_seconds():.1f}s"
        )
        
        return result
    
    def _process_source(self, scraper, result: ProcessingResult):
        """Process a single source"""
        source_name = scraper.config.name
        logger.info(f"Processing source: {source_name}")
        
        start_time = datetime.now()
        
        try:
            # Fetch ads
            ads = scraper.fetch_ads()
            result.total_ads_processed += len(ads)
            
            logger.info(f"Found {len(ads)} ads from {source_name}")
            
            # Process each ad
            new_ads = 0
            errors = 0
            
            for ad in ads:
                try:
                    # Check if we've already processed this ad
                    if ad.ad_id in self._processed_ad_ids:
                        continue
                    
                    self._processed_ad_ids.add(ad.ad_id)
                    new_ads += 1
                    
                    # Save to database
                    db_ad = save_car_ad(self.session, ad)
                    
                    # Apply filters
                    should_process, filter_reason = self.deal_scorer.apply_filters(ad)
                    
                    if not should_process:
                        logger.debug(f"Filtered out: {filter_reason}")
                        continue
                    
                    # Get market comparison
                    if ad.brand and ad.model:
                        market_data = self.market_comparator.compare_vehicle(
                            brand=ad.brand,
                            model=ad.model,
                            year=ad.year,
                            mileage=ad.mileage,
                            fuel_type=ad.fuel_type,
                            transmission=ad.transmission
                        )
                        
                        # Save market comparison
                        if market_data:
                            save_market_comparison(
                                self.session,
                                db_ad.id,
                                {
                                    'market_source': 'combined',
                                    'search_brand': ad.brand,
                                    'search_model': ad.model,
                                    'search_year_min': market_data.autoscout24.search_year_min if market_data.autoscout24 else None,
                                    'search_year_max': market_data.autoscout24.search_year_max if market_data.autoscout24 else None,
                                    'search_mileage_max': market_data.autoscout24.search_mileage_max if market_data.autoscout24 else None,
                                    'search_fuel': ad.fuel_type,
                                    'search_transmission': ad.transmission,
                                    'avg_price': market_data.avg_price,
                                    'median_price': market_data.median_price,
                                    'low_price': market_data.low_price,
                                    'high_price': market_data.high_price,
                                    'comparables_count': market_data.total_comparables,
                                    'reliability_score': market_data.reliability_score,
                                }
                            )
                        
                        # Score the deal
                        score_result = self.deal_scorer.score_deal(ad, market_data)
                        
                        # Save score
                        save_deal_score(self.session, db_ad.id, score_result)
                        
                        result.deals_scored += 1
                        
                        # Check if it's a good deal
                        is_good = (
                            score_result.total_score >= self.settings.telegram.min_score_for_immediate and
                            score_result.net_margin >= self.settings.filters.min_expected_margin and
                            score_result.roi_percent >= self.settings.filters.min_expected_roi and
                            score_result.risk_level != RiskLevel.HIGH
                        )
                        
                        if is_good:
                            result.good_deals_found += 1
                            
                            # Send notification
                            if (self.settings.telegram.notify_immediately and 
                                not db_ad.is_notified):
                                
                                sent = self.notifier.send_deal_alert(ad, score_result)
                                
                                if sent:
                                    mark_as_notified(self.session, db_ad.id)
                                    log_notification(
                                        self.session,
                                        db_ad.id,
                                        'immediate',
                                        True
                                    )
                                    result.notifications_sent += 1
                                    logger.info(f"Sent notification for {ad.brand} {ad.model}")
                                else:
                                    log_notification(
                                        self.session,
                                        db_ad.id,
                                        'immediate',
                                        False
                                    )
                    
                except Exception as e:
                    logger.error(f"Error processing ad {ad.ad_id}: {e}")
                    errors += 1
            
            # Log scraper run
            log_scraper_run(
                self.session,
                source_name,
                start_time,
                datetime.now(),
                len(ads),
                new_ads,
                errors,
                'success' if errors == 0 else 'partial'
            )
            
        except Exception as e:
            logger.error(f"Error in source {source_name}: {e}")
            
            log_scraper_run(
                self.session,
                source_name,
                start_time,
                datetime.now(),
                0,
                0,
                1,
                'failed',
                str(e)
            )
            raise
    
    def _check_and_send_digest(self, result: ProcessingResult):
        """Check and send daily digest"""
        # Simple time-based check (in production, use proper scheduling)
        current_hour = datetime.now().hour
        digest_hour = int(self.settings.telegram.digest_time.split(':')[0])
        
        if current_hour == digest_hour:
            # Get all good deals from today
            from sqlalchemy import and_
            from auto_deal_finder.storage.models import CarAd, DealScore
            
            today = datetime.now().date()
            
            deals = self.session.query(CarAd, DealScore).join(DealScore).filter(
                and_(
                    CarAd.is_active == True,
                    DealScore.total_score >= self.settings.telegram.min_score_for_immediate,
                    CarAd.created_at >= today
                )
            ).order_by(DealScore.total_score.desc()).limit(20).all()
            
            if deals:
                deal_list = [(d[0], d[1]) for d in deals]
                self.notifier.send_top_deals_report(deal_list)
                logger.info(f"Sent daily digest with {len(deals)} deals")
    
    def run_continuous(self, interval_minutes: int = 30):
        """Run the finder continuously"""
        logger.info(f"Starting continuous mode - interval: {interval_minutes} minutes")
        
        while True:
            try:
                self.run_cycle()
            except Exception as e:
                logger.error(f"Error in continuous run: {e}")
            
            # Sleep until next run
            import time
            time.sleep(interval_minutes * 60)


def run():
    """Main entry point"""
    # Initialize
    finder = AutoDealFinder()
    finder.initialize()
    
    # Run one cycle
    result = finder.run_cycle()
    
    # Print summary
    print("\n" + "=" * 50)
    print("PROCESSING SUMMARY")
    print("=" * 50)
    print(f"Total ads processed: {result.total_ads_processed}")
    print(f"Deals scored: {result.deals_scored}")
    print(f"Good deals found: {result.good_deals_found}")
    print(f"Notifications sent: {result.notifications_sent}")
    print(f"Errors: {len(result.errors)}")
    print(f"Duration: {result.duration_seconds():.1f}s")
    
    return result


if __name__ == "__main__":
    run()