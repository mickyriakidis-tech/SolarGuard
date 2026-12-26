import plotly.graph_objects as go

def plot_energy_history(df):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["energy"],
            mode="lines+markers",
            name="Energy (%)",
            line=dict(color="#22C55E", width=2.5)
        )
    )
    if "memory" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df["memory"],
                mode="lines",
                name="Memory Usage (%)",
                line=dict(color="#22D3EE", dash="dash")
            )
        )
    fig.update_layout(
        title="Digital Twin — Resource Evolution [SIMULATED]",
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis_title="Time / Step",
        yaxis_title="Resource Level (%)",
        yaxis=dict(range=[0, 105])
    )
    return fig