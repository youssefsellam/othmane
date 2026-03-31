"""
Auto Deal Finder - Storage Module
"""

from auto_deal_finder.storage.models import (
    Base,
    CarAd,
    MarketComparison,
    PriceHistory,
    DealScore,
    NotificationLog,
    ScraperLog,
    SourceEnum,
    FuelType,
    TransmissionType,
    get_engine,
    get_session,
    init_db,
    get_or_create,
)


def save_car_ad(session, ad_data) -> CarAd:
    """Save car ad to database"""
    from sqlalchemy import and_
    from sqlalchemy import func
    
    # Check if ad already exists
    existing = session.query(CarAd).filter(
        and_(
            CarAd.ad_id == ad_data.ad_id,
            CarAd.source == ad_data.source
        )
    ).first()
    
    if existing:
        # Update existing ad
        for key, value in ad_data.to_dict().items():
            if value is not None and hasattr(existing, key):
                setattr(existing, key, value)
        
        existing.updated_at = func.now()
        session.commit()
        return existing
    else:
        # Create new ad
        new_ad = CarAd(**ad_data.to_dict())
        session.add(new_ad)
        session.commit()
        return new_ad


def get_active_ads(session, source_filter=None):
    """Get all active car ads"""
    query = session.query(CarAd).filter(CarAd.is_active == True)
    
    if source_filter:
        query = query.filter(CarAd.source == source_filter)
    
    return query.all()


def mark_as_notified(session, car_ad_id):
    """Mark ad as notified"""
    from datetime import datetime
    
    ad = session.query(CarAd).get(car_ad_id)
    if ad:
        ad.is_notified = True
        ad.notification_sent_at = datetime.utcnow()
        session.commit()


def save_price_history(session, car_ad_id, price, price_type='current_price'):
    """Save price to history"""
    history = PriceHistory(
        car_ad_id=car_ad_id,
        price=price,
        price_type=price_type
    )
    session.add(history)
    session.commit()


def save_market_comparison(session, car_ad_id, comparison_data):
    """Save market comparison data"""
    comparison = MarketComparison(
        car_ad_id=car_ad_id,
        market_source=comparison_data.get('market_source'),
        search_brand=comparison_data.get('search_brand'),
        search_model=comparison_data.get('search_model'),
        search_year_min=comparison_data.get('search_year_min'),
        search_year_max=comparison_data.get('search_year_max'),
        search_mileage_max=comparison_data.get('search_mileage_max'),
        search_fuel=comparison_data.get('search_fuel'),
        search_transmission=comparison_data.get('search_transmission'),
        avg_price=comparison_data.get('avg_price'),
        median_price=comparison_data.get('median_price'),
        low_price=comparison_data.get('low_price'),
        high_price=comparison_data.get('high_price'),
        comparables_count=comparison_data.get('comparables_count'),
        reliability_score=comparison_data.get('reliability_score'),
    )
    session.add(comparison)
    session.commit()


def save_deal_score(session, car_ad_id, score_result):
    """Save deal score"""
    score = DealScore(
        car_ad_id=car_ad_id,
        total_score=score_result.total_score,
        price_diff_score=score_result.price_diff_score,
        market_demand_score=score_result.market_demand_score,
        reliability_score=score_result.reliability_score,
        mileage_score=score_result.mileage_score,
        year_score=score_result.year_score,
        comparables_score=score_result.comparables_score,
        data_quality_score=score_result.data_quality_score,
        auction_expiry_score=score_result.auction_expiry_score,
        estimated_resale_value=score_result.estimated_resale_value,
        total_acquisition_cost=score_result.total_acquisition_cost,
        estimated_margin=score_result.estimated_gross_margin,
        roi_percent=score_result.roi_percent,
        net_margin=score_result.net_margin,
        classification=score_result.classification.value,
        risk_level=score_result.risk_level.value,
        risk_notes=', '.join(score_result.risk_notes) if score_result.risk_notes else None,
        opportunity_notes=', '.join(score_result.opportunity_notes) if score_result.opportunity_notes else None,
    )
    session.add(score)
    session.commit()


def log_notification(session, car_ad_id, notification_type, sent_successfully, error_message=None):
    """Log notification sent"""
    log = NotificationLog(
        car_ad_id=car_ad_id,
        notification_type=notification_type,
        channel='telegram',
        sent_successfully=sent_successfully,
        error_message=error_message
    )
    session.add(log)
    session.commit()


def log_scraper_run(
    session,
    source,
    started_at,
    completed_at,
    ads_found,
    new_ads,
    errors,
    status,
    error_details=None
):
    """Log scraper execution"""
    from datetime import datetime
    
    log = ScraperLog(
        source=source,
        started_at=started_at,
        completed_at=completed_at,
        duration_seconds=(completed_at - started_at).total_seconds() if started_at and completed_at else None,
        ads_found=ads_found,
        new_ads=new_ads,
        errors=errors,
        status=status,
        error_details=error_details
    )
    session.add(log)
    session.commit()


# For SQLAlchemy func
from sqlalchemy import func

__all__ = [
    'Base',
    'CarAd',
    'MarketComparison', 
    'PriceHistory',
    'DealScore',
    'NotificationLog',
    'ScraperLog',
    'SourceEnum',
    'FuelType',
    'TransmissionType',
    'get_engine',
    'get_session',
    'init_db',
    'get_or_create',
    'save_car_ad',
    'get_active_ads',
    'mark_as_notified',
    'save_price_history',
    'save_market_comparison',
    'save_deal_score',
    'log_notification',
    'log_scraper_run',
]