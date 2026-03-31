"""
Auto Deal Finder - Telegram Notifications Module
"""

import logging
from datetime import datetime
from typing import List, Optional
import requests

from auto_deal_finder.config import get_settings, TelegramConfig
from auto_deal_finder.scrapers.base import CarAdData
from auto_deal_finder.deal_scoring import DealScoringResult, DealClassification, RiskLevel


logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send notifications via Telegram"""
    
    def __init__(self):
        self.settings = get_settings()
        self.config: TelegramConfig = self.settings.telegram
        self.enabled = self.config.enabled
    
    def send_deal_alert(
        self,
        car_ad: CarAdData,
        score_result: DealScoringResult
    ) -> bool:
        """
        Send a deal alert for a single car.
        
        Args:
            car_ad: Car advertisement data
            score_result: Scoring result
            
        Returns:
            True if sent successfully
        """
        if not self.enabled:
            logger.info("Telegram notifications disabled")
            return False
        
        if not self.config.bot_token or not self.config.chat_id:
            logger.warning("Telegram bot token or chat_id not configured")
            return False
        
        message = self._format_deal_message(car_ad, score_result)
        
        return self._send_message(message)
    
    def send_daily_digest(
        self,
        deals: List[tuple[CarAdData, DealScoringResult]]
    ) -> bool:
        """
        Send a daily digest of top deals.
        
        Args:
            deals: List of (car_ad, score_result) tuples
            
        Returns:
            True if sent successfully
        """
        if not self.enabled:
            return False
        
        if not deals:
            logger.info("No deals to send in digest")
            return False
        
        # Sort by score
        sorted_deals = sorted(
            deals, 
            key=lambda x: x[1].total_score, 
            reverse=True
        )[:self.config.top_deals_count]
        
        message = self._format_digest_message(sorted_deals)
        
        return self._send_message(message)
    
    def send_top_deals_report(
        self,
        deals: List[tuple[CarAdData, DealScoringResult]]
    ) -> bool:
        """Send top deals report"""
        if not self.enabled or not deals:
            return False
        
        message = self._format_top_deals_message(deals)
        return self._send_message(message)
    
    def _format_deal_message(
        self,
        car_ad: CarAdData,
        score_result: DealScoringResult
    ) -> str:
        """Format a deal alert message"""
        # Build emoji based on classification
        if score_result.classification == DealClassification.EXCELLENT:
            emoji = "🔥"
        elif score_result.classification == DealClassification.GOOD:
            emoji = "💎"
        else:
            emoji = "⚠️"
        
        # Build risk text
        risk_text = score_result.risk_level.value
        if score_result.risk_notes:
            risk_notes = ", ".join(score_result.risk_notes[:2])
            risk_text = f"{risk_text} ({risk_notes})"
        
        # Format message
        message = f"""{emoji} POSSIBILE AFFARE

📍 Fonte: {car_ad.source.upper()}
🚗 {car_ad.year} {car_ad.brand} {car_ad.model}
   {car_ad.trim or ''}
📊 KM: {car_ad.mileage:,} km
⛽ {car_ad.fuel_type or 'N/D'} | {car_ad.transmission or 'N/D'}
💰 Prezzo attuale: €{car_ad.current_price:,.0f}
📈 Valore stimato: €{score_result.estimated_resale_value:,.0f}
💵 Margine stimato: €{score_result.net_margin:,.0f}
📊 ROI: {score_result.roi_percent:.1f}%
🎯 Score: {score_result.total_score}/100
⚡ Rischio: {risk_text}

🔗 [Vedi annuncio]({car_ad.ad_url})"""
        
        return message
    
    def _format_digest_message(
        self,
        deals: List[tuple[CarAdData, DealScoringResult]]
    ) -> str:
        """Format daily digest message"""
        message = "📊 *RIEPILOGO MIGLIORI OCCASIONI*\n\n"
        
        for i, (car_ad, score) in enumerate(deals, 1):
            emoji = "🔥" if score.classification == DealClassification.EXCELLENT else "💎"
            
            message += (
                f"{emoji} *#{i}* {car_ad.year} {car_ad.brand} {car_ad.model}\n"
                f"   KM: {car_ad.mileage:,} | €{car_ad.current_price:,.0f}\n"
                f"   Valore: €{score.estimated_resale_value:,.0f} | "
                f"Margine: €{score.net_margin:,.0f}\n"
                f"   Score: {score.total_score}/100 | "
                f"[Link]({car_ad.ad_url})\n\n"
            )
        
        message += f"\n_Totale occasioni analizzate: {len(deals)}_"
        
        return message
    
    def _format_top_deals_message(
        self,
        deals: List[tuple[CarAdData, DealScoringResult]]
    ) -> str:
        """Format top deals report"""
        if not deals:
            return "Nessuna occasione rilevata oggi."
        
        message = "🏆 *TOP 10 AUTO DEL GIORNO*\n\n"
        
        sorted_deals = sorted(
            deals,
            key=lambda x: x[1].total_score,
            reverse=True
        )[:10]
        
        for i, (car_ad, score) in enumerate(sorted_deals, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "  "
            
            message += (
                f"{medal} *#{i}* {car_ad.year} {car_ad.brand} {car_ad.model}\n"
                f"   KM: {car_ad.mileage:,} | Prezzo: €{car_ad.current_price:,.0f}\n"
                f"   Margine: €{score.net_margin:,.0f} | "
                f"ROI: {score.roi_percent:.1f}% | "
                f"Score: {score.total_score}\n"
                f"   [Vedi]({car_ad.ad_url})\n\n"
            )
        
        return message
    
    def _send_message(self, message: str) -> bool:
        """Send message to Telegram"""
        if not self.config.bot_token or not self.config.chat_id:
            logger.warning("Telegram not configured")
            return False
        
        url = f"https://api.telegram.org/bot{self.config.bot_token}/sendMessage"
        
        payload = {
            "chat_id": self.config.chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.info("Telegram message sent successfully")
                return True
            else:
                logger.error(f"Telegram API error: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False
    
    def test_connection(self) -> bool:
        """Test Telegram connection"""
        if not self.config.bot_token:
            logger.warning("No bot token configured")
            return False
        
        url = f"https://api.telegram.org/bot{self.config.bot_token}/getMe"
        
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Connected to Telegram bot: {data['result']['first_name']}")
                return True
            return False
        except Exception as e:
            logger.error(f"Telegram connection test failed: {e}")
            return False


# Convenience function
def send_alert(
    car_ad: CarAdData,
    score_result: DealScoringResult
) -> bool:
    """Send deal alert"""
    notifier = TelegramNotifier()
    return notifier.send_deal_alert(car_ad, score_result)


def send_digest(
    deals: List[tuple[CarAdData, DealScoringResult]]
) -> bool:
    """Send daily digest"""
    notifier = TelegramNotifier()
    return notifier.send_daily_digest(deals)


__all__ = [
    'TelegramNotifier',
    'send_alert',
    'send_digest',
]