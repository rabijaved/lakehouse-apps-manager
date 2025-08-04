# Lakehouse App Cost Analysis API
#
# This module provides the backend API for the Lakehouse App Manager to retrieve cost data from system tables.

from datetime import datetime, timedelta
import os
import logging
import time
import pandas as pd

# Import utility functions
from utils import get_workspace_client, get_spark_session, get_app_list, generate_mock_cost_data, get_mock_time_series_data

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize clients
w = get_workspace_client()
spark = get_spark_session()

# Global cache for cost data
_cost_data_cache = {
    'last_updated': None,
    'app_costs': None,
    'daily_costs': {}
}

# Cache expiration time (24 hours in seconds)
CACHE_EXPIRATION = 86400

def get_app_cost_data(start_date, end_date, warning_threshold=100, stop_threshold=1000):
    """
    Get cost data for all apps between the specified dates
    Uses a cache to avoid running the query multiple times per day
    """
    global _cost_data_cache
    
    # Check if we have valid cached data
    current_time = time.time()
    if (_cost_data_cache['last_updated'] is not None and 
        _cost_data_cache['app_costs'] is not None and
        current_time - _cost_data_cache['last_updated'] < CACHE_EXPIRATION):
        logger.info("Using cached cost data (last updated: %s)", 
                   datetime.fromtimestamp(_cost_data_cache['last_updated']).strftime('%Y-%m-%d %H:%M:%S'))
        return _cost_data_cache['app_costs']
    
    # If we reach here, we need to refresh the data
    logger.info("Cache expired or not initialized. Fetching fresh cost data.")
    
    # Convert dates to string format for SQL
    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")
    
    # Query to get app costs from system tables
    query = f"""
    WITH usage_filtered AS (
      SELECT *
      FROM system.billing.usage
      WHERE usage_date BETWEEN '{start_date_str}' AND '{end_date_str}'
      AND usage_metadata.app_name IS NOT NULL
    ),
    prices AS (
      SELECT coalesce(price_end_time, date_add(current_date, 1)) AS coalesced_price_end_time, *
      FROM system.billing.list_prices
      WHERE currency_code = 'USD'
    ),
    list_priced_usd AS (
      SELECT
        usage_metadata.app_name,
        CAST(SUM(u.usage_quantity * p.pricing.default) AS DOUBLE) AS usage_usd,
        date_trunc('DAY', usage_date) AS usage_date
      FROM usage_filtered AS u
      LEFT JOIN prices AS p
        ON u.sku_name = p.sku_name
        AND u.usage_unit = p.usage_unit
        AND (u.usage_end_time BETWEEN p.price_start_time AND p.coalesced_price_end_time)
      GROUP BY usage_metadata.app_name, date_trunc('DAY', usage_date)
    ),
    app_total_cost AS (
      SELECT
        app_name,
        CAST(SUM(usage_usd) AS DOUBLE) AS total_cost
      FROM list_priced_usd
      GROUP BY app_name
    )
    SELECT
      app_name,
      total_cost,
      CASE
        WHEN total_cost > {stop_threshold} THEN 'Critical'
        WHEN total_cost > {warning_threshold} THEN 'Warning'
        ELSE 'Normal'
      END AS warning_level
    FROM app_total_cost
    ORDER BY total_cost DESC
    """
    
    # Execute query
    try:
        # Check if we're in a Databricks environment with spark available
        if spark is not None:
            logger.info("Using Databricks environment to get real cost data")
            try:
                cost_df = spark.sql(query).toPandas()
                
                # Get app details
                apps_df = get_app_list()
                
                # Merge dataframes
                result_df = pd.merge(cost_df, apps_df, on='app_name', how='left')
                
                # Update cache
                _cost_data_cache['last_updated'] = current_time
                _cost_data_cache['app_costs'] = result_df
                
                return result_df
            except Exception as e:
                logger.error(f"Error executing SQL query: {e}")
                # Fall back to mock data
                mock_data = generate_mock_cost_data()
                _cost_data_cache['last_updated'] = current_time
                _cost_data_cache['app_costs'] = mock_data
                return mock_data
        else:
            # Not in a Databricks environment, return mock data
            logger.warning("Not in a Databricks environment, returning mock data")
            mock_data = generate_mock_cost_data()
            _cost_data_cache['last_updated'] = current_time
            _cost_data_cache['app_costs'] = mock_data
            return mock_data
    except Exception as e:
        logger.error(f"Error getting app cost data: {e}")
        # Return mock data if query fails
        mock_data = generate_mock_cost_data()
        _cost_data_cache['last_updated'] = current_time
        _cost_data_cache['app_costs'] = mock_data
        return mock_data

def get_app_cost_time_series(app_name, start_date, end_date):
    """
    Get daily cost data for a specific app between the specified dates
    Uses a cache to avoid running the query multiple times per day
    """
    global _cost_data_cache
    
    # Check if we have valid cached data for this app
    current_time = time.time()
    if (app_name in _cost_data_cache['daily_costs'] and 
        _cost_data_cache['daily_costs'][app_name].get('last_updated') is not None and
        current_time - _cost_data_cache['daily_costs'][app_name]['last_updated'] < CACHE_EXPIRATION):
        logger.info(f"Using cached time series data for {app_name} (last updated: %s)", 
                   datetime.fromtimestamp(_cost_data_cache['daily_costs'][app_name]['last_updated']).strftime('%Y-%m-%d %H:%M:%S'))
        return _cost_data_cache['daily_costs'][app_name]['data']
    
    # If we reach here, we need to refresh the data
    logger.info(f"Cache expired or not initialized for {app_name}. Fetching fresh time series data.")
    
    # Convert dates to string format for SQL
    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")
    
    # Query to get daily app costs from system tables
    query = f"""
    WITH usage_filtered AS (
      SELECT *
      FROM system.billing.usage
      WHERE usage_date BETWEEN '{start_date_str}' AND '{end_date_str}'
      AND usage_metadata.app_name = '{app_name}'
    ),
    prices AS (
      SELECT coalesce(price_end_time, date_add(current_date, 1)) AS coalesced_price_end_time, *
      FROM system.billing.list_prices
      WHERE currency_code = 'USD'
    ),
    list_priced_usd AS (
      SELECT
        usage_date,
        CAST(SUM(u.usage_quantity * p.pricing.default) AS DOUBLE) AS usage_usd
      FROM usage_filtered AS u
      LEFT JOIN prices AS p
        ON u.sku_name = p.sku_name
        AND u.usage_unit = p.usage_unit
        AND (u.usage_end_time BETWEEN p.price_start_time AND p.coalesced_price_end_time)
      GROUP BY usage_date
    )
    SELECT
      usage_date,
      usage_usd AS cost
    FROM list_priced_usd
    ORDER BY usage_date
    """
    
    # Execute query
    try:
        # Check if we're in a Databricks environment with spark available
        if spark is not None:
            logger.info(f"Using Databricks environment to get real cost time series data for {app_name}")
            try:
                cost_df = spark.sql(query).toPandas()
                
                # Ensure we have data for every day in the range
                date_range = pd.date_range(start=start_date, end=end_date)
                date_df = pd.DataFrame({'usage_date': date_range})
                
                # Merge to fill in missing dates
                result_df = pd.merge(date_df, cost_df, on='usage_date', how='left')
                result_df['cost'] = result_df['cost'].fillna(0)
                
                # Update cache
                if app_name not in _cost_data_cache['daily_costs']:
                    _cost_data_cache['daily_costs'][app_name] = {}
                _cost_data_cache['daily_costs'][app_name]['last_updated'] = current_time
                _cost_data_cache['daily_costs'][app_name]['data'] = result_df
                
                return result_df
            except Exception as e:
                logger.error(f"Error executing time series SQL query for {app_name}: {e}")
                # Fall back to mock data
                mock_data = get_mock_time_series_data(app_name, start_date, end_date)
                
                # Update cache with mock data
                if app_name not in _cost_data_cache['daily_costs']:
                    _cost_data_cache['daily_costs'][app_name] = {}
                _cost_data_cache['daily_costs'][app_name]['last_updated'] = current_time
                _cost_data_cache['daily_costs'][app_name]['data'] = mock_data
                
                return mock_data
        else:
            # Not in a Databricks environment, return mock data
            logger.warning(f"Not in a Databricks environment, returning mock time series data for {app_name}")
            mock_data = get_mock_time_series_data(app_name, start_date, end_date)
            
            # Update cache with mock data
            if app_name not in _cost_data_cache['daily_costs']:
                _cost_data_cache['daily_costs'][app_name] = {}
            _cost_data_cache['daily_costs'][app_name]['last_updated'] = current_time
            _cost_data_cache['daily_costs'][app_name]['data'] = mock_data
            
            return mock_data
    except Exception as e:
        logger.error(f"Error getting app cost time series for {app_name}: {e}")
        # Return mock data if query fails
        mock_data = get_mock_time_series_data(app_name, start_date, end_date)
        
        # Update cache with mock data
        if app_name not in _cost_data_cache['daily_costs']:
            _cost_data_cache['daily_costs'][app_name] = {}
        _cost_data_cache['daily_costs'][app_name]['last_updated'] = current_time
        _cost_data_cache['daily_costs'][app_name]['data'] = mock_data
        
        return mock_data

def fetch_all_app_costs(start_date, end_date):
    """
    Bulk fetch cost data for all apps between the specified dates
    This function combines the SQL queries from get_app_cost_data and get_app_cost_time_series
    to fetch all required data in a single query
    """
    global _cost_data_cache
    
    # Check if we have valid cached data
    current_time = time.time()
    if (_cost_data_cache['last_updated'] is not None and 
        _cost_data_cache['app_costs'] is not None and
        current_time - _cost_data_cache['last_updated'] < CACHE_EXPIRATION):
        logger.info("Using cached cost data (last updated: %s)", 
                   datetime.fromtimestamp(_cost_data_cache['last_updated']).strftime('%Y-%m-%d %H:%M:%S'))
        return {
            'app_costs': _cost_data_cache['app_costs'],
            'daily_costs': _cost_data_cache['daily_costs']
        }
    
    # If we reach here, we need to refresh the data
    logger.info("Cache expired or not initialized. Fetching fresh cost data.")
    
    # Convert dates to string format for SQL
    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")
    
    # Query to get both summary and daily app costs in a single query
    query = f"""
    WITH usage_filtered AS (
      SELECT *
      FROM system.billing.usage
      WHERE usage_date BETWEEN '{start_date_str}' AND '{end_date_str}'
      AND usage_metadata.app_name IS NOT NULL
    ),
    prices AS (
      SELECT coalesce(price_end_time, date_add(current_date, 1)) AS coalesced_price_end_time, *
      FROM system.billing.list_prices
      WHERE currency_code = 'USD'
    ),
    daily_costs AS (
      SELECT
        usage_metadata.app_name as app_name,
        date_trunc('DAY', usage_date) AS usage_date,
        CAST(SUM(u.usage_quantity * p.pricing.default) AS DOUBLE) AS cost
      FROM usage_filtered AS u
      LEFT JOIN prices AS p
        ON u.sku_name = p.sku_name
        AND u.usage_unit = p.usage_unit
        AND (u.usage_end_time BETWEEN p.price_start_time AND p.coalesced_price_end_time)
      GROUP BY usage_metadata.app_name, date_trunc('DAY', usage_date)
    )
    SELECT
      app_name,
      usage_date,
      cost,
      SUM(cost) OVER (PARTITION BY app_name) as total_cost
    FROM daily_costs
    ORDER BY app_name, usage_date
    """
    
    # Execute query
    try:
        # Check if we're in a Databricks environment with spark available
        if spark is not None:
            logger.info("Using Databricks environment to get real cost data")
            try:
                # Get all cost data in one query
                all_costs_df = spark.sql(query).toPandas()
                
                # Process the data into the required formats
                
                # 1. App summary costs
                app_summary = all_costs_df.drop_duplicates('app_name')[['app_name', 'total_cost']].copy()
                app_summary['warning_level'] = app_summary['total_cost'].apply(
                    lambda x: 'Critical' if x > 1000 else ('Warning' if x > 100 else 'Normal')
                )
                
                # Get app details
                apps_df = get_app_list()
                
                # Merge app details with cost data
                app_costs_df = pd.merge(app_summary, apps_df, on='app_name', how='left')
                
                # 2. Process daily costs for each app
                daily_costs_dict = {}
                
                for app_name in all_costs_df['app_name'].unique():
                    app_data = all_costs_df[all_costs_df['app_name'] == app_name][['usage_date', 'cost']]
                    
                    # Ensure we have data for every day in the range
                    date_range = pd.date_range(start=start_date, end=end_date)
                    date_df = pd.DataFrame({'usage_date': date_range})
                    
                    # Merge to fill in missing dates
                    result_df = pd.merge(date_df, app_data, on='usage_date', how='left')
                    result_df['cost'] = result_df['cost'].fillna(0)
                    
                    # Store in the dictionary
                    daily_costs_dict[app_name] = {
                        'last_updated': current_time,
                        'data': result_df
                    }
                
                # Update cache
                _cost_data_cache['last_updated'] = current_time
                _cost_data_cache['app_costs'] = app_costs_df
                _cost_data_cache['daily_costs'] = daily_costs_dict
                
                return {
                    'app_costs': app_costs_df,
                    'daily_costs': daily_costs_dict
                }
                
            except Exception as e:
                logger.error(f"Error executing SQL query: {e}")
                # Fall back to mock data
                return get_mock_all_costs(start_date, end_date)
        else:
            # Not in a Databricks environment, return mock data
            logger.warning("Not in a Databricks environment, returning mock data")
            return get_mock_all_costs(start_date, end_date)
    except Exception as e:
        logger.error(f"Error getting app cost data: {e}")
        # Return mock data if query fails
        return get_mock_all_costs(start_date, end_date)

def get_mock_all_costs(start_date, end_date):
    """Generate mock data for all app costs"""
    import random
    
    # Generate mock app cost summary
    app_costs_df = generate_mock_cost_data()
    
    # Generate mock daily costs for each app
    daily_costs_dict = {}
    current_time = time.time()
    
    for _, row in app_costs_df.iterrows():
        app_name = row['app_name']
        daily_costs_dict[app_name] = {
            'last_updated': current_time,
            'data': get_mock_time_series_data(app_name, start_date, end_date)
        }
    
    return {
        'app_costs': app_costs_df,
        'daily_costs': daily_costs_dict
    }

# Example usage when running in a Databricks notebook
if __name__ == "__main__":
    try:
        # Only run this in a notebook context
        if spark is not None:
            logger.info("Running example usage in notebook context")
            start_date = datetime.now() - timedelta(days=30)
            end_date = datetime.now()

            # Get all apps with cost data using bulk fetch
            all_costs = fetch_all_app_costs(start_date, end_date)
            
            if 'display' in globals():
                print("App summary costs:")
                display(all_costs['app_costs'])
                
                # Show daily costs for the first app
                if len(all_costs['app_costs']) > 0:
                    app_name = all_costs['app_costs'].iloc[0]['app_name']
                    print(f"Daily costs for {app_name}:")
                    display(all_costs['daily_costs'][app_name]['data'])
            else:
                print("App summary costs:")
                print(all_costs['app_costs'])
                
                # Show daily costs for the first app
                if len(all_costs['app_costs']) > 0:
                    app_name = all_costs['app_costs'].iloc[0]['app_name']
                    print(f"Daily costs for {app_name}:")
                    print(all_costs['daily_costs'][app_name]['data'])
        else:
            logger.info("Not running in a Databricks notebook context with Spark")
    except Exception as e:
        logger.error(f"Error in example usage: {e}")
