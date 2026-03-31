"""
Auto Deal Finder - Main Package
"""

from auto_deal_finder.engine import AutoDealFinder, run
from auto_deal_finder.config import get_settings
from auto_deal_finder.logs import setup_logging, get_logger

__version__ = "1.0.0"
__author__ = "Auto Deal Finder"


__all__ = [
    'AutoDealFinder',
    'run',
    'get_settings',
    'setup_logging',
    'get_logger',
]