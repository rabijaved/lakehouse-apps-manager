# Lakehouse App Manager

A Databricks Lakehouse App for monitoring and managing all your lakehouse apps in one place. This app provides cost analysis, usage metrics, and management capabilities for all deployed lakehouse apps in your workspace.

## Features

- **Dashboard Overview**: View all your lakehouse apps with key metrics like cost, status, and creator
- **Cost Analysis**: Track and analyze the cost of each app over time
- **Usage Metrics**: Monitor compute units and API calls for each app
- **App Management**: Stop or delete apps directly from the interface
- **Filtering & Sorting**: Easily find the apps you're looking for

## Installation

1. Clone this repository to your Databricks workspace
2. Run the `deploy_app.py` notebook to deploy the app
3. Access the app using the URL provided in the notebook output

## Directory Structure

```
lakehouse_app_manager/
├── app.py                  # Main application file
├── assets/                 # Static assets
│   └── styles.css          # CSS styles
├── pages/                  # Dash pages
│   ├── overview.py         # Overview dashboard page
│   └── app_details.py      # App details page
├── cost_analysis_api.py    # Backend API for cost data
├── deploy_app.py           # Deployment notebook
└── lakehouse_app.yaml      # App configuration
```

## Requirements

- Databricks Runtime 13.3 LTS or higher
- Python 3.10 or higher
- Packages:
  - dash==2.14.0
  - plotly==5.18.0
  - pandas==2.0.3
  - databricks-sdk==0.41.0

## Permissions

- All users can view the app
- Admins can manage the app

## License

This project is licensed under the MIT License - see the LICENSE file for details.
