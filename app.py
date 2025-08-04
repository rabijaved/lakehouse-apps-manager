from dash import Dash, html, dcc, page_container
import dash_bootstrap_components as dbc
from dash_iconify import DashIconify
import dash
import os
import logging
import dash_mantine_components as dmc
from utils import get_workspace_client, get_spark_session, THEME

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize the app
app = Dash(__name__, 
           use_pages=True,
           external_stylesheets=[dbc.themes.BOOTSTRAP],
           suppress_callback_exceptions=True)

app.title = "Lakehouse App Manager"

# Try to initialize Databricks client
w = get_workspace_client()

# Initialize Spark session if possible
spark = get_spark_session()

# Make spark available globally if it was initialized
if spark:
    import builtins
    builtins.spark = spark

# Main app layout with Material UI components
app.layout = dmc.MantineProvider(
    theme=THEME,
    children=html.Div(
        style={"display": "flex", "flexDirection": "column", "height": "100vh"},
        children=[
            # Header/Navbar with Material UI styling
            dmc.AppShell(
                header=dmc.Header(
                    height=60,
                    children=dmc.Group(
                        position="apart",
                        align="center",
                        style={"height": "100%", "padding": "0 20px"},
                        children=[
                            dmc.Group(
                                children=[
                                    dmc.Title("Lakehouse App Manager", order=3, color="white"),
                                ],
                                spacing="xs",
                            )
                        ],
                    ),
                    style={"backgroundColor": "#1890ff", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"},
                ),
                children=html.Div(
                    style={"flex": "1", "overflow": "auto", "backgroundColor": "#121212"},
                    children=[page_container]
                ),
                styles={"main": {"backgroundColor": "#121212"}},
            ),
        ]
    )
)

if __name__ == '__main__':
    import sys
    port = 8050
    if len(sys.argv) > 1 and sys.argv[1].startswith('--port='):
        port = int(sys.argv[1].split('=')[1])
    app.run(debug=True, host='0.0.0.0', port=port)
