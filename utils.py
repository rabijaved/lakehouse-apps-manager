"""
Utility functions for the Lakehouse App Manager
This module contains shared functions and configurations used across the application
"""

import os
import logging
from datetime import datetime, timedelta
import pandas as pd
from databricks.sdk import WorkspaceClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Databricks client with better error handling
def get_workspace_client():
    """Get a Databricks WorkspaceClient instance"""
    try:
        w = WorkspaceClient()
        logger.info(f"Successfully initialized WorkspaceClient with host: {w.config.host}")
        return w
    except Exception as e:
        logger.error(f"Failed to initialize WorkspaceClient: {e}")
        return None

# Initialize Spark session if possible
def get_spark_session():
    """Get a Databricks Connect Spark session"""
    try:
        from databricks.connect import DatabricksSession
        
        # Try to get cluster ID from environment or use serverless
        cluster_id = os.environ.get('DATABRICKS_CLUSTER_ID')
        
        if cluster_id:
            logger.info(f"Attempting to connect to cluster ID: {cluster_id}")
            spark = DatabricksSession.builder.cluster_id(cluster_id).getOrCreate()
        else:
            logger.info("Attempting to use serverless compute")
            spark = DatabricksSession.builder.serverless().getOrCreate()
            
        logger.info("Successfully created Databricks Connect session")
        return spark
    except Exception as e:
        logger.warning(f"Could not initialize Databricks Connect session: {e}")
        return None

# Function to truncate text if it exceeds a certain length
def truncate_text(text, max_length=100):
    """Truncate text if it exceeds max_length and add ellipsis"""
    if text and len(text) > max_length:
        return text[:max_length] + "..."
    return text



# Function to get app data from Databricks API
def generate_app_data():
    try:
        # Initialize Databricks client
        w = get_workspace_client()
        
        # If no connection to Databricks, use mock data
        if w is None:
            print("No Databricks connection. Using mock data.")
            # Create mock data
            mock_data = []
            now = datetime.now()
            app_names = ["Customer360", "SalesAnalytics", "InventoryTracker", "MarketingDashboard", "FinancialReporting"]
            statuses = ["ACTIVE", "ACTIVE", "STOPPED", "ACTIVE", "STOPPED"]
            
            for i, (name, status) in enumerate(zip(app_names, statuses)):
                app_id = f"mock-app-{i}"
                description = f"Mock {name} application for demonstration purposes."
                source_code_path = f"/Workspace/Apps/{name}"
                url = f"https://example.com/apps/{name}"
                
                # Generate mock cost data
                app_hash = hash(name)
                base_cost = abs(app_hash % 100) / 10
                daily_costs = []
                
                for j in range(30):
                    date = now - timedelta(days=29-j)
                    day_hash = hash(f"{name}_{j}")
                    cost = round(base_cost + abs(day_hash % 100) / 20, 2)
                    daily_costs.append({
                        'date': date.strftime('%Y-%m-%d'),
                        'cost': cost
                    })
                
                total_cost = sum(item['cost'] for item in daily_costs)
                
                # Add resources based on app type
                resources = []
                if i % 2 == 0:
                    resources.append(f"Job ID: mock-job-{i}")
                    resources.append(f"SQL Warehouse ID: mock-warehouse-{i}")
                if i % 3 == 0:
                    resources.append(f"Serving Endpoint: {name}-endpoint")
                
                mock_data.append({
                    'id': app_id,
                    'name': name,
                    'creator': f"user{(i%3)+1}@example.com",
                    'start_date': (now - timedelta(days=90+i*10)).strftime('%Y-%m-%d'),
                    'last_updated': f"{i*24+12}",
                    'status': status,
                    'daily_costs': daily_costs,
                    'total_cost': round(total_cost, 2),
                    'description': description,
                    'source_code_path': source_code_path,
                    'url': url,
                    'resources': resources
                })

            return pd.DataFrame(mock_data)
        
        # Get list of apps from Databricks
        apps_list = list(w.apps.list())
        
        # Process app data
        data = []
        now = datetime.now()
        start_date_obj = (now - timedelta(days=30)).date()
        
        for i, app in enumerate(apps_list):
            # Get app status
            app_status = app.compute_status.state.name
            
            # Extract additional info from API response
            description = getattr(app, 'description', '')
            source_code_path = getattr(app, 'default_source_code_path', '')
            url = getattr(app, 'url', '')
            resources = []
            if hasattr(app, 'resources') and app.resources:
                for r in app.resources:
                    if r.job:
                        resources.append(f"Job ID: {r.job.id}")
                    if r.sql_warehouse:
                        resources.append(f"SQL Warehouse ID: {r.sql_warehouse.id}")
                    if r.secret:
                        resources.append(f"Secret: {r.secret.key}")
                    if r.serving_endpoint:
                        resources.append(f"Serving Endpoint: {r.serving_endpoint.name}")
            
            # Generate cost data based on app ID for consistency
            app_hash = hash(str(app.id))
            base_cost = abs(app_hash % 100) / 10
            daily_costs = []
            for j in range(30):
                date = now - timedelta(days=29-j)
                # Convert datetime to date for comparison to avoid type mismatch
                if date.date() >= start_date_obj:
                    day_hash = hash(f"{app.id}_{j}")
                    cost = round(base_cost + abs(day_hash % 100) / 20, 2)
                    daily_costs.append({
                        'date': date.strftime('%Y-%m-%d'),
                        'cost': cost
                    })
            total_cost = sum(item['cost'] for item in daily_costs)
            
            data.append({
                'id': app.id,
                'name': app.name,
                'creator': app.creator if app.creator else "Unknown",
                'start_date': pd.to_datetime(app.create_time).strftime('%Y-%m-%d'),
                'last_updated': pd.to_datetime(app.update_time).strftime('%Y-%m-%d'),
                'status': app_status,
                'daily_costs': daily_costs,
                'total_cost': round(total_cost, 2),
                'description': description,
                'source_code_path': source_code_path,
                'url': url,
                'resources': resources
            })
        
        return pd.DataFrame(data) if data else pd.DataFrame(columns=['id', 'name', 'creator', 'start_date', 'last_updated', 'status', 'daily_costs', 'total_cost', 'description', 'source_code_path', 'url', 'resources'])
    
    except Exception as e:
        print(f"Error fetching app data from Databricks API: {e}")
        # Return mock data on error but avoid infinite recursion
        mock_data = []
        now = datetime.now()
        app_names = ["Customer360", "SalesAnalytics", "InventoryTracker", "MarketingDashboard", "FinancialReporting"]
        statuses = ["ACTIVE", "ACTIVE", "STOPPED", "ACTIVE", "STOPPED"]
        
        for i, (name, status) in enumerate(zip(app_names, statuses)):
            app_id = f"mock-app-{i}"
            description = f"Mock {name} application for demonstration purposes."
            source_code_path = f"/Workspace/Apps/{name}"
            url = f"https://example.com/apps/{name}"
            
            # Generate mock cost data
            app_hash = hash(name)
            base_cost = abs(app_hash % 100) / 10
            daily_costs = []
            
            for j in range(30):
                date = now - timedelta(days=29-j)
                day_hash = hash(f"{name}_{j}")
                cost = round(base_cost + abs(day_hash % 100) / 20, 2)
                daily_costs.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'cost': cost
                })
            
            total_cost = sum(item['cost'] for item in daily_costs)
            
            # Add resources based on app type
            resources = []
            if i % 2 == 0:
                resources.append(f"Job ID: mock-job-{i}")
                resources.append(f"SQL Warehouse ID: mock-warehouse-{i}")
            if i % 3 == 0:
                resources.append(f"Serving Endpoint: {name}-endpoint")
            
            mock_data.append({
                'id': app_id,
                'name': name,
                'creator': f"user{(i%3)+1}@example.com",
                'start_date': (now - timedelta(days=90+i*10)).strftime('%Y-%m-%d'),
                'last_updated': f"{i*24+12}",
                'status': status,
                'daily_costs': daily_costs,
                'total_cost': round(total_cost, 2),
                'description': description,
                'source_code_path': source_code_path,
                'url': url,
                'resources': resources
            })
        
        return pd.DataFrame(mock_data)


# UI Theme definition
THEME = {
    "colorScheme": "dark",
    "primaryColor": "blue",
    "colors": {
        "blue": [
            "#e6f7ff",
            "#bae7ff",
            "#91d5ff",
            "#69c0ff",
            "#40a9ff",
            "#1890ff",
            "#096dd9",
            "#0050b3",
            "#003a8c",
            "#002766",
        ]
    },
    "shadows": {
        "xs": "0 1px 3px rgba(255, 255, 255, 0.05), 0 1px 2px rgba(255, 255, 255, 0.1)",
        "sm": "0 1px 3px rgba(255, 255, 255, 0.05), 0 1px 2px rgba(255, 255, 255, 0.1)",
        "md": "0 4px 6px -1px rgba(255, 255, 255, 0.1), 0 2px 4px -1px rgba(255, 255, 255, 0.06)",
        "lg": "0 10px 15px -3px rgba(255, 255, 255, 0.1), 0 4px 6px -2px rgba(255, 255, 255, 0.05)",
        "xl": "0 20px 25px -5px rgba(255, 255, 255, 0.1), 0 10px 10px -5px rgba(255, 255, 255, 0.04)",
    },
    "radius": {
        "xs": "2px",
        "sm": "4px",
        "md": "8px",
        "lg": "16px",
        "xl": "32px",
    },
    "fontFamily": "'Roboto', 'Helvetica', 'Arial', sans-serif",
    "fontSizes": {
        "xs": "12px",
        "sm": "14px",
        "md": "16px",
        "lg": "18px",
        "xl": "20px",
    },
}

# Generate mock data for testing when not connected to Databricks
def generate_mock_cost_data():
    """Helper function to return mock cost data"""
    return pd.DataFrame({
        'app_name': ["Customer360", "SalesAnalytics", "InventoryTracker"],
        'total_cost': [120.45, 85.30, 45.20],
        'warning_level': ['Warning', 'Normal', 'Normal'],
        'creator': ['user1@example.com', 'user2@example.com', 'user1@example.com'],
        'status': ['RUNNING', 'RUNNING', 'STOPPED'],
        'url': ['https://example.com/app1', 'https://example.com/app2', 'https://example.com/app3']
    })

def get_mock_time_series_data(app_name, start_date, end_date):
    """Helper function to return mock time series data"""
    import random
    date_range = pd.date_range(start=start_date, end=end_date)
    
    # Generate some random cost data for the app
    # Use different ranges based on app name to make it more realistic
    if app_name == "Customer360":
        costs = [round(random.uniform(5, 20), 2) for _ in range(len(date_range))]
    elif app_name == "SalesAnalytics":
        costs = [round(random.uniform(3, 15), 2) for _ in range(len(date_range))]
    else:
        costs = [round(random.uniform(1, 10), 2) for _ in range(len(date_range))]
        
    return pd.DataFrame({
        'usage_date': date_range,
        'cost': costs
    })
