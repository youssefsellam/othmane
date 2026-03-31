#!/usr/bin/env python3
"""
Auto Deal Finder - Command Line Interface
"""

import argparse
import sys
from pathlib import Path

from auto_deal_finder import AutoDealFinder, get_settings, setup_logging
from auto_deal_finder.storage import init_db, get_session
from auto_deal_finder.utils import export_to_csv, export_to_json


def cmd_run(args):
    """Run the deal finder"""
    setup_logging()
    
    finder = AutoDealFinder()
    finder.initialize()
    
    if args.continuous:
        finder.run_continuous(args.interval)
    else:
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
        
        if result.errors:
            print("\nErrors:")
            for error in result.errors:
                print(f"  - {error}")
        
        return 0 if result.good_deals_found > 0 else 1
    
    return 0


def cmd_init(args):
    """Initialize database"""
    setup_logging()
    
    print("Initializing database...")
    init_db()
    print("Database initialized!")
    
    return 0


def cmd_export(args):
    """Export deals to file"""
    setup_logging()
    
    session = get_session()
    
    # Query deals
    from auto_deal_finder.storage.models import CarAd, DealScore
    
    query = session.query(CarAd, DealScore).join(DealScore)
    
    if args.min_score:
        query = query.filter(DealScore.total_score >= args.min_score)
    
    if args.source:
        query = query.filter(CarAd.source == args.source)
    
    deals = query.order_by(DealScore.total_score.desc()).limit(args.limit).all()
    
    if not deals:
        print("No deals found")
        return 1
    
    # Export
    if args.output.endswith('.csv'):
        export_to_csv(deals, args.output)
    elif args.output.endswith('.json'):
        export_to_json(deals, args.output)
    else:
        print("Output must be .csv or .json")
        return 1
    
    return 0


def cmd_config(args):
    """Show configuration"""
    settings = get_settings()
    
    print("Current Configuration:")
    print("=" * 50)
    
    print("\nSources:")
    for name in ['clickar', 'auto1', 'bca', 'fallco']:
        config = getattr(settings.sources, name)
        status = "✓ Enabled" if config.enabled else "✗ Disabled"
        print(f"  {name}: {status}")
    
    print("\nMarket Sources:")
    for name in ['autoscout24', 'subito']:
        config = getattr(settings.market_sources, name)
        status = "✓ Enabled" if config.enabled else "✗ Disabled"
        print(f"  {name}: {status}")
    
    print("\nFilters:")
    print(f"  Max Price: €{settings.filters.max_price}")
    print(f"  Max Mileage: {settings.filters.max_mileage} km")
    print(f"  Min Year: {settings.filters.min_year}")
    print(f"  Min Margin: €{settings.filters.min_expected_margin}")
    print(f"  Min ROI: {settings.filters.min_expected_roi}%")
    
    print("\nTelegram:")
    print(f"  Enabled: {settings.telegram.enabled}")
    print(f"  Min Score: {settings.telegram.min_score_for_immediate}")
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Auto Deal Finder - Find the best car deals"
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Run command
    run_parser = subparsers.add_parser('run', help='Run the deal finder')
    run_parser.add_argument(
        '--continuous', '-c',
        action='store_true',
        help='Run continuously'
    )
    run_parser.add_argument(
        '--interval', '-i',
        type=int,
        default=30,
        help='Interval in minutes (default: 30)'
    )
    
    # Init command
    init_parser = subparsers.add_parser('init', help='Initialize database')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export deals to file')
    export_parser.add_argument(
        '--output', '-o',
        required=True,
        help='Output file path'
    )
    export_parser.add_argument(
        '--min-score',
        type=int,
        help='Minimum score filter'
    )
    export_parser.add_argument(
        '--source',
        help='Source filter'
    )
    export_parser.add_argument(
        '--limit',
        type=int,
        default=100,
        help='Maximum number of deals'
    )
    
    # Config command
    config_parser = subparsers.add_parser('config', help='Show configuration')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Execute command
    commands = {
        'run': cmd_run,
        'init': cmd_init,
        'export': cmd_export,
        'config': cmd_config,
    }
    
    return commands[args.command](args)


if __name__ == '__main__':
    sys.exit(main())