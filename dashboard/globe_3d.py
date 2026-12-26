import streamlit.components.v1 as components

def render_webgl_earth(risk_score: float, decision: str, altitude_km: float = 550.0, inclination_deg: float = 97.6):
    orbit_hex = "#ef4444" if risk_score >= 70 else ("#f59e0b" if risk_score >= 35 else "#38bdf8")
    shield_flag = "true" if decision == "PROTECTIVE" else "false"

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body {{ margin: 0; padding: 0; background: #030711; overflow: hidden; font-family: 'Segoe UI', Consolas, monospace; display: flex; justify-content: center; align-items: center; }}
        #hud-card {{
          position: absolute; top: 12px; right: 12px; background: rgba(8, 16, 30, 0.90);
          border: 1px solid #1e3a5f; border-radius: 6px; padding: 8px 12px; color: #e2e8f0; font-size: 11px; z-index: 10;
          box-shadow: 0 4px 12px rgba(0,0,0,0.6);
        }}
        #legend-bar {{
          position: absolute; bottom: 8px; left: 12px; color: #94a3b8; font-size: 10px;
          background: rgba(4, 9, 20, 0.85); padding: 4px 10px; border-radius: 4px; border: 1px solid #132238; z-index: 10;
        }}
      </style>
    </head>
    <body>
      <div id="hud-card">
        <div style="color:#38bdf8; font-weight:800; letter-spacing:0.5px;">SOLARGUARD-02 [SIMULATED]</div>
        <div style="color:#94a3b8; margin-top:2px;">Alt {altitude_km:.1f} km | Vel 7.59 km/s</div>
        <div style="color:#94a3b8;">Incl {inclination_deg}° | Mode: <strong style="color:{orbit_hex};">{decision}</strong></div>
      </div>
      <div id="legend-bar">
        <span style="color:#fff;">●</span> Current Position &nbsp;&nbsp;
        <span style="color:{orbit_hex};">━━</span> Ground Track [SIMULATED] &nbsp;&nbsp;
        <span style="color:#fbbf24;">●</span> Coverage Horizon
      </div>
      <canvas id="spaceCanvas" width="560" height="370"></canvas>

      <script>
        var canvas = document.getElementById("spaceCanvas");
        var ctx = canvas.getContext("2d");
        var rot = 0.55;
        var satAngle = 0.48;
        var orbitColor = "{orbit_hex}";
        var shieldActive = {shield_flag};

        function drawFrame() {{
          var w = 560, h = 370;
          var cx = 270, cy = 185, r = 116;

          ctx.fillStyle = "#030711";
          ctx.fillRect(0, 0, w, h);

          // Deep Space Stars
          ctx.fillStyle = "rgba(255, 255, 255, 0.7)";
          for (var i = 0; i < 85; i++) {{
            var sx0 = (i * 139 + 23) % w;
            var sy0 = (i * 97 + 11) % h;
            ctx.fillRect(sx0, sy0, (i % 3 === 0) ? 1.8 : 1, (i % 3 === 0) ? 1.8 : 1);
          }}

          // Back Orbit Ring
          ctx.save();
          ctx.translate(cx, cy);
          ctx.rotate(-0.44);
          ctx.strokeStyle = orbitColor;
          ctx.globalAlpha = 0.30;
          ctx.lineWidth = 2.2;
          ctx.beginPath();
          ctx.ellipse(0, 0, 215, 68, 0, Math.PI, Math.PI * 2);
          ctx.stroke();
          ctx.restore();

          // Outer Blue Atmosphere Halo (OrbitTrack Style)
          var halo = ctx.createRadialGradient(cx, cy, r * 0.90, cx, cy, r * 1.24);
          halo.addColorStop(0, "rgba(56, 189, 248, 0.55)");
          halo.addColorStop(0.5, "rgba(2, 132, 199, 0.18)");
          halo.addColorStop(1, "rgba(3, 7, 17, 0)");
          ctx.fillStyle = halo;
          ctx.beginPath();
          ctx.arc(cx, cy, r * 1.24, 0, Math.PI * 2);
          ctx.fill();

          // Dark Deep-Ocean Earth Body
          var earthGrad = ctx.createRadialGradient(cx - 42, cy - 36, 15, cx, cy, r);
          earthGrad.addColorStop(0, "#0f294a");
          earthGrad.addColorStop(0.55, "#061326");
          earthGrad.addColorStop(1, "#02060d");
          ctx.fillStyle = earthGrad;
          ctx.beginPath();
          ctx.arc(cx, cy, r, 0, Math.PI * 2);
          ctx.fill();

          // Clip inside Earth for Continents, Night Lights & Lat/Lon Grid
          ctx.save();
          ctx.beginPath();
          ctx.arc(cx, cy, r, 0, Math.PI * 2);
          ctx.clip();

          // Stylized Continents with Illuminated Coastlines & City Lights
          var continents = [
            {{ dx: 0.0, dy: -32, rx: 44, ry: 24, a: 0.2 }},
            {{ dx: 0.4, dy: 28, rx: 30, ry: 42, a: -0.15 }},
            {{ dx: 2.2, dy: -15, rx: 52, ry: 34, a: 0.1 }},
            {{ dx: -2.1, dy: 18, rx: 36, ry: 28, a: -0.25 }}
          ];
          for (var c = 0; c < continents.length; c++) {{
            var cont = continents[c];
            var px = cx + Math.sin(rot + cont.dx) * 68;
            var vis = Math.cos(rot + cont.dx);
            if (vis > -0.3) {{
              ctx.fillStyle = "rgba(18, 46, 82, 0.85)";
              ctx.strokeStyle = "rgba(56, 189, 248, 0.45)";
              ctx.lineWidth = 1;
              ctx.beginPath();
              ctx.ellipse(px, cy + cont.dy, cont.rx * Math.max(0.25, Math.abs(vis)), cont.ry, cont.a, 0, Math.PI * 2);
              ctx.fill();
              ctx.stroke();

              // Golden City Light Clusters
              ctx.fillStyle = "rgba(251, 191, 36, 0.75)";
              ctx.fillRect(px - 6, cy + cont.dy - 4, 2.5, 2.5);
              ctx.fillRect(px + 8, cy + cont.dy + 5, 2, 2);
              ctx.fillRect(px - 2, cy + cont.dy + 8, 2.5, 2);
            }}
          }}

          // Subtle Coordinate Grid
          ctx.strokeStyle = "rgba(56, 189, 248, 0.12)";
          ctx.lineWidth = 0.8;
          for (var lat = -60; lat <= 60; lat += 30) {{
            var yOff = r * Math.sin(lat * Math.PI / 180);
            var rLat = r * Math.cos(lat * Math.PI / 180);
            ctx.beginPath(); ctx.ellipse(cx, cy + yOff, rLat, rLat * 0.16, 0, 0, Math.PI * 2); ctx.stroke();
          }}
          ctx.restore();

          // Rim Light on Earth Edge
          ctx.strokeStyle = "rgba(125, 211, 252, 0.55)";
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          ctx.arc(cx, cy, r, 0, Math.PI * 2);
          ctx.stroke();

          // Front Orbit Path & Detailed 3D Spacecraft
          ctx.save();
          ctx.translate(cx, cy);
          ctx.rotate(-0.44);
          ctx.strokeStyle = orbitColor;
          ctx.globalAlpha = 0.95;
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.ellipse(0, 0, 215, 68, 0, 0, Math.PI);
          ctx.stroke();

          var sx = 215 * Math.cos(satAngle);
          var sy = 68 * Math.sin(satAngle);

          // Golden Coverage Footprint Cone
          var coneGrad = ctx.createLinearGradient(sx, sy, sx * 0.45, sy * 0.45);
          coneGrad.addColorStop(0, "rgba(251, 191, 36, 0.35)");
          coneGrad.addColorStop(1, "rgba(251, 191, 36, 0.03)");
          ctx.fillStyle = coneGrad;
          ctx.beginPath();
          ctx.moveTo(sx, sy);
          ctx.lineTo(sx * 0.45 - 22, sy * 0.45 + 16);
          ctx.lineTo(sx * 0.45 + 22, sy * 0.45 - 16);
          ctx.closePath();
          ctx.fill();

          // Detailed Satellite (Blue Solar Arrays + Gold Foil Bus)
          ctx.save();
          ctx.translate(sx, sy);
          ctx.rotate(0.35);
          ctx.fillStyle = "#1d4ed8";
          ctx.strokeStyle = "#60a5fa";
          ctx.lineWidth = 1;
          ctx.fillRect(-26, -4, 18, 8); ctx.strokeRect(-26, -4, 18, 8);
          ctx.fillRect(8, -4, 18, 8); ctx.strokeRect(8, -4, 18, 8);
          ctx.fillStyle = "#f59e0b";
          ctx.fillRect(-6, -6, 12, 12);
          ctx.restore();

          // Protective Radiation Shield
          if (shieldActive) {{
            ctx.strokeStyle = "#ef4444";
            ctx.lineWidth = 2;
            ctx.setLineDash([4, 3]);
            ctx.beginPath();
            ctx.arc(sx, sy, 30, 0, Math.PI * 2);
            ctx.stroke();
            ctx.setLineDash([]);
          }}
          ctx.restore();

          rot += 0.0025;
          satAngle = (satAngle + 0.004) % (Math.PI * 2);
          requestAnimationFrame(drawFrame);
        }}
        drawFrame();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=375)