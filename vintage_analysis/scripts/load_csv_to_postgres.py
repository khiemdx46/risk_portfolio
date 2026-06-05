#!/usr/bin/env python3
"""
Script để import CSV files vào PostgreSQL schema 'raw'

Cách sử dụng:
    python scripts/load_csv_to_postgres.py \
        --postgres-url "postgresql://user:password@localhost:5432/database" \
        --csv-dir "data/raw" \
        --schema "raw"

Hoặc sử dụng config file:
    python scripts/load_csv_to_postgres.py --config config.yaml
"""

import os
import argparse
import pandas as pd
from sqlalchemy import create_engine, text, inspect
import logging
from pathlib import Path
import yaml

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_file):
    """Load configuration from YAML file."""
    if not os.path.exists(config_file):
        raise FileNotFoundError(f"Config file not found: {config_file}")
    
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


def create_schema_if_not_exists(engine, schema_name):
    """Create schema if it doesn't exist."""
    with engine.connect() as conn:
        # Check if schema exists
        query = text(f"""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.schemata 
                WHERE schema_name = '{schema_name}'
            );
        """)
        result = conn.execute(query).scalar()
        
        if not result:
            logger.info(f"Creating schema '{schema_name}'...")
            conn.execute(text(f"CREATE SCHEMA {schema_name};"))
            conn.commit()
            logger.info(f"Schema '{schema_name}' created successfully.")
        else:
            logger.info(f"Schema '{schema_name}' already exists.")


def import_csv_to_table(
    engine,
    csv_path,
    table_name,
    schema_name='raw',
    if_exists='replace',
    chunksize=10000,
    **kwargs
):
    """
    Import CSV file to PostgreSQL table.
    
    Args:
        engine: SQLAlchemy engine
        csv_path: Path to CSV file
        table_name: Target table name
        schema_name: Target schema name
        if_exists: How to behave if table exists ('fail', 'replace', 'append')
        chunksize: Number of rows to insert at a time
        **kwargs: Additional arguments to pass to pd.read_csv()
    """
    try:
        logger.info(f"Reading CSV file: {csv_path}")
        df = pd.read_csv(csv_path, **kwargs)
        
        logger.info(f"Shape: {df.shape[0]} rows × {df.shape[1]} columns")
        logger.info(f"Columns: {list(df.columns)}")
        
        # Clean column names: lowercase and replace spaces with underscores
        df.columns = [col.lower().replace(' ', '_') for col in df.columns]
        
        logger.info(f"Loading data to table '{schema_name}.{table_name}'...")
        df.to_sql(
            table_name,
            engine,
            schema=schema_name,
            if_exists=if_exists,
            index=False,
            chunksize=chunksize,
            method='multi'
        )
        
        logger.info(f"✓ Successfully loaded {df.shape[0]} rows to {schema_name}.{table_name}")
        return True
        
    except Exception as e:
        logger.error(f"✗ Error loading {csv_path}: {str(e)}")
        return False


def get_csv_mapping(csv_dir, csv_table_mapping=None):
    """
    Get mapping of CSV files to table names.
    
    If csv_table_mapping is provided, use it.
    Otherwise, infer from CSV filenames (remove .csv extension).
    """
    csv_files = {}
    
    for file in os.listdir(csv_dir):
        if file.endswith('.csv'):
            csv_path = os.path.join(csv_dir, file)
            
            # Infer table name from filename or use mapping
            if csv_table_mapping and file in csv_table_mapping:
                table_name = csv_table_mapping[file]
            else:
                table_name = file.replace('.csv', '')
            
            csv_files[csv_path] = table_name
    
    return csv_files


def main():
    parser = argparse.ArgumentParser(
        description='Load CSV files to PostgreSQL',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Using command line arguments
  python load_csv_to_postgres.py \\
    --postgres-url "postgresql://user:password@localhost:5432/mydb" \\
    --csv-dir "data/raw" \\
    --schema "raw"

  # Using config file
  python load_csv_to_postgres.py --config config.yaml
        """
    )
    
    parser.add_argument(
        '--config',
        help='Path to YAML config file'
    )
    parser.add_argument(
        '--postgres-url',
        help='PostgreSQL connection URL'
    )
    parser.add_argument(
        '--csv-dir',
        help='Directory containing CSV files',
        default='data/raw'
    )
    parser.add_argument(
        '--schema',
        help='Target schema name',
        default='raw'
    )
    parser.add_argument(
        '--if-exists',
        choices=['fail', 'replace', 'append'],
        default='replace',
        help='How to behave if table exists'
    )
    parser.add_argument(
        '--chunksize',
        type=int,
        default=10000,
        help='Number of rows to insert at a time'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config:
        config = load_config(args.config)
        postgres_url = config.get('postgres_url', args.postgres_url)
        csv_dir = config.get('csv_dir', args.csv_dir)
        schema_name = config.get('schema', args.schema)
        csv_table_mapping = config.get('csv_table_mapping', {})
    else:
        postgres_url = args.postgres_url
        csv_dir = args.csv_dir
        schema_name = args.schema
        csv_table_mapping = {}
    
    # Validate inputs
    if not postgres_url:
        parser.error("PostgreSQL URL is required (use --postgres-url or --config)")
    
    if not os.path.isdir(csv_dir):
        parser.error(f"CSV directory not found: {csv_dir}")
    
    # Create engine
    logger.info(f"Connecting to PostgreSQL: {postgres_url}")
    try:
        engine = create_engine(postgres_url)
        # Test connection
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("✓ Successfully connected to PostgreSQL")
    except Exception as e:
        logger.error(f"✗ Failed to connect to PostgreSQL: {str(e)}")
        return 1
    
    # Create schema if not exists
    try:
        create_schema_if_not_exists(engine, schema_name)
    except Exception as e:
        logger.error(f"✗ Failed to create schema: {str(e)}")
        return 1
    
    # Get CSV files
    csv_mapping = get_csv_mapping(csv_dir, csv_table_mapping)
    
    if not csv_mapping:
        logger.warning(f"No CSV files found in {csv_dir}")
        return 0
    
    logger.info(f"Found {len(csv_mapping)} CSV file(s)")
    logger.info("=" * 60)
    
    # Load each CSV file
    successful = 0
    failed = 0
    
    for csv_path, table_name in csv_mapping.items():
        if import_csv_to_table(
            engine,
            csv_path,
            table_name,
            schema_name=schema_name,
            if_exists=args.if_exists,
            chunksize=args.chunksize
        ):
            successful += 1
        else:
            failed += 1
        
        logger.info("-" * 60)
    
    # Summary
    logger.info(f"Summary: {successful} successful, {failed} failed")
    
    if failed == 0:
        logger.info("✓ All CSV files loaded successfully!")
        return 0
    else:
        logger.error(f"✗ {failed} CSV file(s) failed to load")
        return 1


if __name__ == '__main__':
    exit(main())
