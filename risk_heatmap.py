import plotly.express as px

def create_risk_heatmap(df):
    fig = px.density_heatmap(
        df,
        x="speed",
        y="bz",
        title="Space Weather Risk Analysis (Data Distribution)"
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis_title="Solar Wind Speed (km/s)",
        yaxis_title="IMF Bz (nT)"
    )
    return fig