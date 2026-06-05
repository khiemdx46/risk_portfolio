#!/usr/bin/env python3
"""
Interactive setup script for Vintage Analysis DBT project

Cách sử dụng:
    python scripts/setup.py
"""

import os
import sys
import shutil
from pathlib import Path
from configparser import ConfigParser
import subprocess


def print_header(text):
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def print_step(number, text):
    print(f"\n[{number}] {text}")
    print("-" * 60)


def create_config_from_input():
    """Interactively create config file from user input."""
    print_step(1, "PostgreSQL Database Configuration")
    
    host = input("Database Host [localhost]: ").strip() or "localhost"
    port = input("Database Port [5432]: ").strip() or "5432"
    db_name = input("Database Name [vintage_db]: ").strip() or "vintage_db"
    db_user = input("Database User [postgres]: ").strip() or "postgres"
    db_password = input("Database Password: ").strip()
    
    if not db_password:
        print("⚠ Warning: No password provided")
        db_password = input("Database Password (retry): ").strip()
    
    postgres_url = f"postgresql://{db_user}:{db_password}@{host}:{port}/{db_name}"
    
    # Create config file
    config_content = f"""# PostgreSQL Connection Configuration
postgres_url: "{postgres_url}"

# CSV directory
csv_dir: "data/raw"

# Target schema in PostgreSQL
schema: "raw"

# (Optional) Mapping of CSV filenames to table names
csv_table_mapping:
  bureau_balance.csv: bureau_balance
  bureau.csv: bureau
  application_train.csv: application_train
"""
    
    config_path = "scripts/config.yaml"
    with open(config_path, 'w') as f:
        f.write(config_content)
    
    print(f"\n✓ Config file created: {config_path}")
    
    # Create dbt profiles.yml
    profiles_content = f"""
vintage_analysis:
  outputs:
    dev:
      type: postgres
      host: {host}
      user: {db_user}
      password: {db_password}
      port: {port}
      dbname: {db_name}
      schema: public
      threads: 4
      keepalives_idle: 0

    prod:
      type: postgres
      host: {host}
      user: {db_user}
      password: {db_password}
      port: {port}
      dbname: {db_name}
      schema: public
      threads: 8

  target: dev
"""
    
    profiles_path = "profiles.yml"
    with open(profiles_path, 'w') as f:
        f.write(profiles_content.strip())
    
    print(f"✓ DBT profiles created: {profiles_path}")
    
    return postgres_url


def check_python_packages():
    """Check if required Python packages are installed."""
    print_step(2, "Checking Python Dependencies")
    
    required_packages = ['pandas', 'sqlalchemy', 'psycopg2', 'yaml']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            print(f"✗ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        install = input("\nInstall missing packages? (y/n): ").strip().lower()
        
        if install == 'y':
            print("\nInstalling packages...")
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            print("✓ Packages installed")
    
    return len(missing_packages) == 0


def test_postgres_connection(postgres_url):
    """Test PostgreSQL connection."""
    print_step(3, "Testing PostgreSQL Connection")
    
    try:
        from sqlalchemy import create_engine, text
        engine = create_engine(postgres_url)
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✓ Connected to PostgreSQL")
            print(f"  Version: {version.split(',')[0]}")
            return True
    except Exception as e:
        print(f"✗ Connection failed: {str(e)}")
        return False


def check_csv_files():
    """Check if CSV files exist."""
    print_step(4, "Checking CSV Files")
    
    csv_dir = "data/raw"
    required_files = [
        'bureau_balance.csv',
        'bureau.csv',
        'application_train.csv'
    ]
    
    found_files = []
    missing_files = []
    
    for file in required_files:
        filepath = os.path.join(csv_dir, file)
        if os.path.exists(filepath):
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            print(f"✓ {file} ({size_mb:.2f} MB)")
            found_files.append(file)
        else:
            print(f"✗ {file}")
            missing_files.append(file)
    
    if missing_files:
        print(f"\nMissing files: {', '.join(missing_files)}")
        print("\nPlease download these files from:")
        print("  https://www.kaggle.com/c/home-credit-default-risk/data")
        print(f"\nAnd place them in: {csv_dir}/")
        return False
    
    return True


def import_csv_to_postgres(postgres_url):
    """Import CSV files to PostgreSQL."""
    print_step(5, "Importing CSV Files to PostgreSQL")
    
    try:
        subprocess.run([
            sys.executable,
            "scripts/load_csv_to_postgres.py",
            "--config", "scripts/config.yaml"
        ], check=True)
        print("✓ CSV files imported successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Import failed: {str(e)}")
        return False


def run_dbt_debug():
    """Run dbt debug."""
    print_step(6, "Running dbt debug")
    
    try:
        subprocess.run(["dbt", "debug"], check=True)
        print("✓ dbt debug passed")
        return True
    except FileNotFoundError:
        print("⚠ dbt not found. Install dbt-postgres:")
        print("  pip install dbt-postgres")
        return False
    except subprocess.CalledProcessError as e:
        print(f"✗ dbt debug failed")
        return False


def main():
    print_header("Vintage Analysis - Setup Wizard")
    print("This script will help you set up the Vintage Analysis DBT project.")
    
    # Step 1: Create config from user input
    postgres_url = create_config_from_input()
    
    # Step 2: Check Python packages
    if not check_python_packages():
        print("⚠ Some packages are missing. Please install them manually:")
        print("  pip install -r requirements.txt")
    
    # Step 3: Test PostgreSQL connection
    if not test_postgres_connection(postgres_url):
        print("\n✗ Setup failed: Cannot connect to PostgreSQL")
        sys.exit(1)
    
    # Step 4: Check CSV files
    has_csv = check_csv_files()
    
    if has_csv:
        # Step 5: Import CSV to PostgreSQL
        if not import_csv_to_postgres(postgres_url):
            print("\n⚠ CSV import failed. You can retry later with:")
            print("  python scripts/load_csv_to_postgres.py --config scripts/config.yaml")
    
    # Step 6: Run dbt debug
    print_step(6, "dbt Configuration")
    try:
        subprocess.run(["dbt", "debug"], cwd=".")
    except FileNotFoundError:
        print("⚠ dbt not installed. Install with:")
        print("  pip install dbt-postgres")
    
    # Summary
    print_header("Setup Complete! 🎉")
    print("Next steps:")
    print("  1. Download CSV files from Kaggle (if not done)")
    print("  2. Place them in: data/raw/")
    print("  3. Run: python scripts/load_csv_to_postgres.py --config scripts/config.yaml")
    print("  4. Run: dbt run")
    print("  5. Query results: SELECT * FROM marts.fct_vintage_cohort_matrix")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✗ Setup cancelled")
        sys.exit(0)
