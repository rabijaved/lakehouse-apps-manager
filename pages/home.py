import dash
from dash import html, dcc, callback, Input, Output, State
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random

# Import utility functions
from utils import get_workspace_client, truncate_text, generate_app_data

dash.register_page(__name__, path='/', title='Lakehouse Apps Dashboard')

# Generate app data
df = generate_app_data()

# Layout for the dashboard with Material UI styling
layout = html.Div(
    style={"padding": "20px", "backgroundColor": "#121212", "color": "white"},
    children=[

        # Material UI Date Range Picker
        dmc.Paper(
            style={
                "marginBottom": "15px",
                "padding": "10px 24px",
                "backgroundColor": "#23272F",
                "borderRadius": "8px",
            },
            shadow="sm",
            withBorder=True,
            children=[
                dmc.Group(
                    position="apart",
                    align="center",
                    children=[
                        dmc.Text("Select Date Range:", weight=500, size="md", color="white"),
                        dmc.DateRangePicker(
                            id='date-range-picker',
                            minDate=datetime(2020, 1, 1),
                            maxDate=datetime.now(),
                            value=[(datetime.now() - timedelta(days=30)).date(), datetime.now().date()],
                            style={
                                "width": "320px",
                            },
                            inputFormat="YYYY-MM-DD",
                            styles={
                                "input": {
                                    "backgroundColor": "#1E1E1E",
                                    "color": "#fff",
                                    "border": "1px solid #444",
                                },
                                "root": {
                                    "backgroundColor": "#1E1E1E",
                                }
                            }
                        )
                    ]
                )
            ]
        ),
     
        dmc.Grid(
            children=[
                dmc.Col(
                    span=5,
                    children=[
                
                        # Stats cards using Material UI
                        dmc.SimpleGrid(
                            cols=2,
                            spacing="md",
                            breakpoints=[
                                {"maxWidth": 1200, "cols": 1, "spacing": "sm"},
                                {"maxWidth": 755, "cols": 1, "spacing": "sm"},
                            ],
                            style={"marginBottom": "15px"},
                            children=[
                                dmc.Paper(
                                    shadow="sm",
                                    p="md",
                                    radius="md",
                                    withBorder=True,
                                    style={"backgroundColor": "#1E1E1E"},
                                    children=[
                                        dmc.Group(
                                            position="apart",
                                            children=[
                                                dmc.Text("Total Apps", color="#AAA", size="sm"),
                                                DashIconify(icon="mdi:apps", width=24, color="#1890ff"),
                                            ]
                                        ),
                                        dmc.Title(f"{len(df)}", order=3, style={"color": "white", "marginTop": 10}),
                                    ]
                                ),
                                dmc.Paper(
                                    shadow="sm",
                                    p="md",
                                    radius="md",
                                    withBorder=True,
                                    style={"backgroundColor": "#1E1E1E"},
                                    children=[
                                        dmc.Group(
                                            position="apart",
                                            children=[
                                                dmc.Text("Total Cost", color="#AAA", size="sm"),
                                                DashIconify(icon="mdi:currency-usd", width=24, color="#1890ff"),
                                            ]
                                        ),
                                        dmc.Title(f"${df['total_cost'].sum():.2f}", order=3, style={"color": "white", "marginTop": 10}),
                                    ]
                                ),
                            ]
                        ),

                        
                        # Stats cards using Material UI
                        dmc.SimpleGrid(
                            cols=2,
                            spacing="md",
                            breakpoints=[
                                {"maxWidth": 1200, "cols": 1, "spacing": "sm"},
                                {"maxWidth": 755, "cols": 1, "spacing": "sm"},
                            ],
                            style={"marginBottom": "15px"},
                            children=[
                                dmc.Paper(
                                    shadow="sm",
                                    p="md",
                                    radius="md",
                                    withBorder=True,
                                    style={"backgroundColor": "#1E1E1E"},
                                    children=[
                                        dmc.Group(
                                            position="apart",
                                            children=[
                                                dmc.Text("Active", color="#4CAF50", size="sm"),
                                                DashIconify(icon="mdi:check-circle", width=24, color="#4CAF50"),
                                            ]
                                        ),
                                        dmc.Title(f"{len(df[df['status'] == 'ACTIVE'])}", order=3, style={"color": "white", "marginTop": 10}),
                                    ]
                                ),
                                dmc.Paper(
                                    shadow="sm",
                                    p="md",
                                    radius="md",
                                    withBorder=True,
                                    style={"backgroundColor": "#1E1E1E"},
                                    children=[
                                        dmc.Group(
                                            position="apart",
                                            children=[
                                                dmc.Text("Stopped", color="#F44336", size="sm"),
                                                DashIconify(icon="mdi:stop-circle", width=24, color="#F44336"),
                                            ]
                                        ),
                                        dmc.Title(f"{len(df[df['status'] == 'STOPPED'])}", order=3, style={"color": "white", "marginTop": 10}),
                                    ]
                                ),
                            ]
                        ),

                        dmc.Paper(
                            shadow="sm",
                            p="md",
                            radius="md",
                            withBorder=True,
                            style={"backgroundColor": "#1E1E1E"},
                            children=[
                                dmc.Title("Cost Over Time", order=4, style={"color": "white"}),
                                dcc.Graph(id='cost-time-chart-home'),
                            ]
                        )
                    ]
                ),
                
                dmc.Col(
                    span=7,
                    children=[
                        dmc.Paper(
                            shadow="sm",
                            p="md",
                            radius="md",
                            withBorder=True,
                            style={"backgroundColor": "#1E1E1E"},
                            children=[
                                dmc.Group(
                                    position="apart",
                                    align="center",
                                    children=[
                                        dmc.Title("Lakehouse Apps", order=4, style={"margin": 0, "color": "white"}),
                                        dmc.Group(
                                            children=[
                                                dmc.SegmentedControl(
                                                    id="status-filter",
                                                    value="ACTIVE",
                                                    data=[
                                                        {"value": "ALL", "label": "All"},
                                                        {"value": "ACTIVE", "label": "Active"},
                                                        {"value": "STOPPED", "label": "Stopped"}
                                                    ],
                                                    color="blue",
                                                    style={"marginRight": "10px"}
                                                ),
                                                dmc.TextInput(
                                                    id="search-input-home",
                                                    placeholder="Search by name or creator...",
                                                    icon=DashIconify(icon="mdi:magnify", width=20),
                                                    style={"width": "250px","marginBottom": "10px"},
                                                    styles={
                                                        "input": {
                                                            "backgroundColor": "#333",
                                                            "color": "white",
                                                            "border": "1px solid #444"
                                                        }
                                                    }
                                                )
                                            ]
                                        )
                                    ]
                                ),
                                html.Div(id="app-list-home", style={"maxHeight": "659px", "overflowY": "auto"}),
                            ]
                        )
                    ]
                )
            ]
        )
    ]
)

def wrap_every_100_chars(s: str) -> str:
    return "<br>".join(textwrap.wrap(s, 100))

# Callback to update app list based on search and status filter
@callback(
    Output("app-list-home", "children"),
    [Input("search-input-home", "value"),
     Input("status-filter", "value")]
)
def update_app_list(search_term, status_filter):
    filtered_df = df
    
    # Apply status filter
    if status_filter and status_filter != "ALL":
        filtered_df = filtered_df[filtered_df['status'] == status_filter]
    
    # Apply search filter
    if search_term:
        search_term = search_term.lower()
        filtered_df = filtered_df[
            filtered_df['name'].str.lower().str.contains(search_term) | 
            filtered_df['creator'].str.lower().str.contains(search_term)
        ]
    
    app_cards = []
    for _, row in filtered_df.iterrows():
        status_color = "green" if row['status'] == "ACTIVE" else "red"
        app_id = f"app-{row['id']}"
        
        app_cards.append(
            dmc.Paper(
                shadow="sm",
                p="md",
                radius="md",
                withBorder=True,
                style={"backgroundColor": "#1E1E1E", "marginBottom": "15px"},
                children=[
                    dmc.Group(
                        position="apart",
                        align="flex-start",
                        children=[
                            dmc.Stack(
                                spacing="xs",
                                children=[
                                    dmc.Group(
                                        children=[
                                            dmc.Title(row['name'], order=5, style={"color": "white", "margin": 0}),
                                            dmc.Badge(
                                                row['status'],
                                                color=status_color,
                                                variant="filled",
                                                size="lg"
                                            ),
                                            dmc.Badge(
                                                f"Cost: ${row['total_cost']:.2f}",
                                                color="blue",
                                                variant="filled",
                                                size="lg"
                                            )
                                        ]
                                    ),
                                    dmc.Text(f"Creator: {row['creator']}", color="#AAA", size="sm"),
                                    row['description'] != "" and dmc.Text(
                                        f"Description: {truncate_text(row['description'], 100)}", 
                                        color="#AAA", 
                                        size="xs",
                                        style={"wordWrap": "break-word", "whiteSpace": "normal", "maxWidth": "100%", "overflow": "hidden"}
                                    ),
                                    dmc.Text(
                                        f"Source Code Path: {truncate_text(row['source_code_path'], 100)}", 
                                        color="#AAA", 
                                        size="xs",
                                        style={"wordWrap": "break-word", "whiteSpace": "normal", "maxWidth": "100%", "overflow": "hidden"}
                                    ),
                                    row['resources'] and dmc.Stack(
                                        spacing="xs",
                                        style={"marginTop": "5px"},
                                        children=[
                                            dmc.Text("Resources:", color="#AAA", size="xs", weight=500),
                                            dmc.List(
                                                [dmc.ListItem(children=truncate_text(res, 100), style={"wordWrap": "break-word", "whiteSpace": "normal"}) 
                                                 for res in row['resources']] if row['resources'] else [dmc.ListItem("None")],
                                                size="xs",
                                                spacing="xs",
                                                style={"color": "#DDD", "fontSize": "12px"}
                                            )
                                        ]
                                    ),
                                    dmc.Group(
                                        style={"marginTop": "5px"},
                                        children=[
                                            dmc.Text(
                                                f"Created: {row['start_date']}", 
                                                color="#AAA", size="xs",
                                                style={"marginRight": "10px"}
                                            ),
                                            dmc.Text(
                                                f"Last updated: {row['last_updated']}", 
                                                color="#AAA", size="xs",
                                                style={"marginRight": "10px"}
                                            ) if row['status'] == "ACTIVE" else None
                                        ]
                                    ),
                                ]
                            ),
                            dmc.Stack(
                                spacing="xs",
                                children=[btn for btn in [
                                    dmc.Button(
                                        "View Details",
                                        id=f"view-btn-{app_id}",
                                        color="blue",
                                        variant="filled",
                                        fullWidth=True,
                                        size="sm"
                                    ),
                                    dmc.Button(
                                        "Stop" if row['status'] == "ACTIVE" else "Start",
                                        id=f"action-btn-{app_id}",
                                        color="red" if row['status'] == "ACTIVE" else "green",
                                        variant="filled",
                                        fullWidth=True,
                                        size="sm"
                                    ),
                                    row['status'] == "ACTIVE" and row['url'] and html.A(
                                        dmc.Button(
                                            "Open App",
                                            id={"type": "open-btn", "index": str(row['id'])},
                                            color="blue",
                                            variant="light",
                                            fullWidth=True,
                                            size="sm",
                                            leftIcon=DashIconify(icon="mdi:open-in-new", width=16)
                                        ),
                                        href=row['url'],
                                        target="_blank",
                                        style={"textDecoration": "none", "width": "100%"}
                                    )
                                ] if btn]
                            )
                        ]
                    )
                ]
            )
        )
    
    if not app_cards:
        return dmc.Alert(
            title="No apps found",
            color="blue",
            children="No apps found matching your search criteria.",
            variant="filled",
            withCloseButton=False,
        )
    
    return app_cards

# Callback to update cost over time chart
@callback(
    Output("cost-time-chart-home", "figure"),
    [Input("search-input-home", "value"),
     Input("status-filter", "value"),
     Input("date-range-picker", "value")]
)
def update_cost_chart(search_term, status_filter, date_range):
    if not date_range or len(date_range) != 2:
        return go.Figure()
    
    # Handle date objects or strings appropriately
    if isinstance(date_range[0], str):
        start_date_str = date_range[0]
        end_date_str = date_range[1]
    else:
        start_date_str = date_range[0].strftime('%Y-%m-%d')
        end_date_str = date_range[1].strftime('%Y-%m-%d')
    
    # Filter data based on status and search term
    filtered_df = df
    
    # Apply status filter
    if status_filter and status_filter != "ALL":
        filtered_df = filtered_df[filtered_df['status'] == status_filter]
    
    # Apply search filter
    if search_term:
        search_term = search_term.lower()
        filtered_df = filtered_df[
            filtered_df['name'].str.lower().str.contains(search_term) | 
            filtered_df['creator'].str.lower().str.contains(search_term)
        ]
    
    # Prepare data for the chart
    all_dates = set()
    for _, row in filtered_df.iterrows():
        for cost_data in row['daily_costs']:
            if start_date_str <= cost_data['date'] <= end_date_str:
                all_dates.add(cost_data['date'])
    
    all_dates = sorted(list(all_dates))
    costs_by_date = {date: 0 for date in all_dates}
    
    for _, row in filtered_df.iterrows():
        for cost_data in row['daily_costs']:
            if cost_data['date'] in costs_by_date:
                costs_by_date[cost_data['date']] += cost_data['cost']
    
    dates = list(costs_by_date.keys())
    costs = list(costs_by_date.values())
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, 
        y=costs, 
        mode='lines+markers',
        line=dict(color='#1890ff', width=2),
        marker=dict(size=6, color='#1890ff'),
        name='Daily Cost'
    ))
    
    fig.update_layout(
        margin=dict(l=20, r=20, t=20, b=30),
        xaxis_title="Date",
        yaxis_title="Cost ($)",
        hovermode="x unified",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.1)',
            tickfont=dict(color='white')
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.1)',
            tickfont=dict(color='white')
        )
    )
    
    return fig
