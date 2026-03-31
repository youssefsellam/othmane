"""
Auto Deal Finder - Scheduler Module
"""

import logging
from datetime import datetime
from typing import Callable, Optional
import threading
import time

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from auto_deal_finder.config import get_settings, SchedulerConfig


logger = logging.getLogger(__name__)


class DealFinderScheduler:
    """Scheduler for automated car deal searching"""
    
    def __init__(self):
        self.settings = get_settings()
        self.config: SchedulerConfig = self.settings.scheduler
        self.scheduler = None
        self.running = False
    
    def start(
        self,
        job_function: Callable,
        interval_minutes: Optional[int] = None
    ):
        """
        Start the scheduler.
        
        Args:
            job_function: Function to run on schedule
            interval_minutes: Override default interval
        """
        if not self.config.enabled:
            logger.info("Scheduler is disabled in configuration")
            return
        
        interval = interval_minutes or self.config.interval_minutes
        
        self.scheduler = BackgroundScheduler()
        
        self.scheduler.add_job(
            job_function,
            trigger=IntervalTrigger(minutes=interval),
            id='deal_finder_job',
            name='Car Deal Finder Scan',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.running = True
        
        logger.info(f"Scheduler started - running every {interval} minutes")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.running = False
            logger.info("Scheduler stopped")
    
    def is_running(self) -> bool:
        """Check if scheduler is running"""
        return self.running
    
    def run_now(self):
        """Trigger immediate run"""
        if self.scheduler:
            self.scheduler.get_job('deal_finder_job').modify(next_run_time=datetime.now())
            logger.info("Triggered immediate scan")


class SimpleScheduler:
    """Simple scheduler using threading for basic needs"""
    
    def __init__(self, interval_minutes: int = 30):
        self.interval_minutes = interval_minutes
        self.running = False
        self.thread = None
        self.job_function = None
    
    def start(self, job_function: Callable):
        """Start the scheduler"""
        self.job_function = job_function
        self.running = True
        
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        
        logger.info(f"Simple scheduler started - every {self.interval_minutes} minutes")
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Simple scheduler stopped")
    
    def _run_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                if self.job_function:
                    self.job_function()
            except Exception as e:
                logger.error(f"Error in scheduled job: {e}")
            
            # Sleep for interval
            time.sleep(self.interval_minutes * 60)
    
    def is_running(self) -> bool:
        """Check if running"""
        return self.running


def run_continuously(interval_minutes: int = 30):
    """
    Decorator for running a function continuously.
    
    Usage:
        @run_continuously(interval_minutes=30)
        def my_job():
            print("Running job")
    """
    def decorator(func: Callable):
        def wrapper(*args, **kwargs):
            logger.info(f"Starting continuous run for {func.__name__}")
            
            while True:
                try:
                    func(*args, **kwargs)
                except Exception as e:
                    logger.error(f"Error in {func.__name__}: {e}")
                
                time.sleep(interval_minutes * 60)
        
        return wrapper
    return decorator


__all__ = [
    'DealFinderScheduler',
    'SimpleScheduler',
    'run_continuously',
]