# Databricks notebook source
# MAGIC %md
# MAGIC # Deploy Lakehouse App Manager
# MAGIC
# MAGIC This notebook deploys the Lakehouse App Manager application that allows you to monitor and manage all your lakehouse apps in one place.

# COMMAND ----------

# MAGIC %pip install databricks-sdk==0.41.0

# COMMAND ----------

# DBTITLE 1,Deploy the app
import os
from databricks.sdk import WorkspaceClient

# Initialize WorkspaceClient
w = WorkspaceClient()

# Define app path
app_path = "/Users/rabi.abbasi@databricks.com/lakehouse_app_manager"

# Deploy the app
app = w.apps.create(
    name="lakehouse-app-manager",
    manifest_path=f"{app_path}/lakehouse_app.yaml",
    source_path=app_path
)

# Print app URL
print(f"App deployed successfully! Access it at: {app.url}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## App Features
# MAGIC
# MAGIC The Lakehouse App Manager provides the following features:
# MAGIC
# MAGIC 1. **Dashboard Overview**: View all your lakehouse apps with key metrics like cost, status, and creator.
# MAGIC 2. **Cost Analysis**: Track and analyze the cost of each app over time.
# MAGIC 3. **Usage Metrics**: Monitor compute units and API calls for each app.
# MAGIC 4. **App Management**: Stop or delete apps directly from the interface.
# MAGIC 5. **Filtering & Sorting**: Easily find the apps you're looking for.
# MAGIC
# MAGIC ## How to Use
# MAGIC
# MAGIC 1. Open the app using the URL provided above.
# MAGIC 2. View the overview dashboard to see all your apps.
# MAGIC 3. Click on an app to view detailed metrics and management options.
# MAGIC 4. Use the filters to customize your view.
# MAGIC
# MAGIC ## Permissions
# MAGIC
# MAGIC - All users can view the app
# MAGIC - Admins can manage the app
