"""
Gradio Web UI for Sikka AI Routing Engine.
Interactive RTL Arabic interface for testing and showcasing the routing model.
Compatible with Gradio 6.0+.
"""

import sys
from pathlib import Path
from typing import Dict, List, Any

import gradio as gr

# Ensure src package is importable when running from project root
sys.path.append(str(Path(__file__).parent))

from src.engine import RouteOptimizer

# ---------------------------------------------------------------------------
# Initialise the engine ONCE at module level
# ---------------------------------------------------------------------------
print("🚀 Loading Sikka routing engine...")
optimizer = RouteOptimizer()

# Build reverse mapping: Arabic name → integer ID
name_to_id: Dict[str, int] = {name: sid for sid, name in optimizer.station_names.items()}
sorted_station_names: List[str] = sorted(name_to_id.keys())

print(f"✅ Engine ready — {optimizer.graph.number_of_nodes()} stations, "
      f"{optimizer.graph.number_of_edges()} edges")

# Arabic rank labels
RANK_ARABIC = {1: "الأول", 2: "الثاني", 3: "الثالث"}

# Preference display mapping
PREF_ARABIC = {
    "cheapest": "الأرخص",
    "fastest": "الأسرع",
    "balanced": "متوازن",
}


# ---------------------------------------------------------------------------
# HTML rendering helpers
# ---------------------------------------------------------------------------

def _render_leg(leg: Dict[str, Any], index: int) -> str:
    """Render a single trip leg as an HTML row."""
    return f"""
    <div style="display:flex; align-items:center; gap:12px;
                padding:10px 14px; background:#f8f9fa; border-radius:8px;
                margin-bottom:8px; direction:rtl;">
        <div style="background:#1a73e8; color:#fff; width:28px; height:28px;
                    border-radius:50%; display:flex; align-items:center;
                    justify-content:center; font-weight:700; font-size:0.85em;
                    flex-shrink:0;">{index}</div>
        <div style="flex:1;">
            <div style="font-weight:600; color:#2c3e50;">
                {leg['from_station']} ← {leg['to_station']}
            </div>
            <div style="font-size:0.88em; color:#666; margin-top:3px;">
                💰 {leg['price']:.1f} ج.م &nbsp;|&nbsp;
                ⏱️ {leg['time_mins']} دقيقة &nbsp;|&nbsp;
                📏 {leg['distance_km']:.1f} كم
            </div>
        </div>
    </div>"""


def _render_route_card(route: Dict[str, Any]) -> str:
    """Render a single route as a styled HTML card."""
    rank = route["rank"]
    rank_label = RANK_ARABIC.get(rank, str(rank))

    legs_html = "".join(
        _render_leg(leg, i) for i, leg in enumerate(route["details"], 1)
    )

    stations_path = " ← ".join(route["stations_sequence"])

    return f"""
    <div style="border:2px solid #e1e8ed; border-radius:14px; padding:22px;
                margin-bottom:20px; background:#fff;
                box-shadow:0 2px 10px rgba(0,0,0,0.08);">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center;
                    margin-bottom:16px;">
            <h3 style="margin:0; color:#1a73e8;">🎯 الخيار {rank_label}</h3>
            <span style="background:#e8f0fe; color:#1a73e8; padding:5px 14px;
                         border-radius:20px; font-weight:600; font-size:0.88em;">
                Score: {route['score']}
            </span>
        </div>

        <!-- Summary stats -->
        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px;
                    margin-bottom:18px;">
            <div style="text-align:center; padding:12px; background:#f0f7ff;
                        border-radius:8px;">
                <div style="font-size:1.4em; font-weight:700; color:#1a73e8;">
                    {route['total_price']:.1f}
                </div>
                <div style="font-size:0.85em; color:#666;">ج.م إجمالي</div>
            </div>
            <div style="text-align:center; padding:12px; background:#f0fff4;
                        border-radius:8px;">
                <div style="font-size:1.4em; font-weight:700; color:#0f9d58;">
                    {route['total_time_min']}
                </div>
                <div style="font-size:0.85em; color:#666;">دقيقة</div>
            </div>
            <div style="text-align:center; padding:12px; background:#fff8e1;
                        border-radius:8px;">
                <div style="font-size:1.4em; font-weight:700; color:#f9ab00;">
                    {route['total_distance_km']}
                </div>
                <div style="font-size:0.85em; color:#666;">كم</div>
            </div>
            <div style="text-align:center; padding:12px; background:#fce4ec;
                        border-radius:8px;">
                <div style="font-size:1.4em; font-weight:700; color:#d93025;">
                    {route['transfers']}
                </div>
                <div style="font-size:0.85em; color:#666;">نقلات</div>
            </div>
        </div>

        <!-- Station sequence -->
        <div style="margin-bottom:16px;">
            <div style="font-weight:600; color:#2c3e50; margin-bottom:8px;">🛤️ مسار الرحلة:</div>
            <div style="background:#f8f9fa; padding:12px; border-radius:8px;
                        direction:rtl; font-size:0.95em;">
                {stations_path}
            </div>
        </div>

        <!-- Detailed legs -->
        <div>
            <div style="font-weight:600; color:#2c3e50; margin-bottom:8px;">📋 تفاصيل الرحلة:</div>
            {legs_html}
        </div>
    </div>"""


# ---------------------------------------------------------------------------
# Core callback
# ---------------------------------------------------------------------------

def find_routes(source_name: str, dest_name: str, preference: str) -> str:
    """Map Arabic names → IDs, call the engine, and render HTML results."""

    # Validation
    if not source_name or not dest_name:
        return ('<div style="color:#d93025; padding:16px; background:#fce8e6;'
                'border-radius:8px;">⚠️ الرجاء اختيار محطتي الانطلاق والوصول</div>')

    if source_name == dest_name:
        return ('<div style="color:#d93025; padding:16px; background:#fce8e6;'
                'border-radius:8px;">⚠️ محطة الانطلاق والوصول يجب أن تكونا مختلفتين</div>')

    src_id = name_to_id.get(source_name)
    dst_id = name_to_id.get(dest_name)

    if src_id is None:
        return (f'<div style="color:#d93025; padding:16px; background:#fce8e6;'
                f'border-radius:8px;">❌ محطة الانطلاق "{source_name}" غير موجودة</div>')
    if dst_id is None:
        return (f'<div style="color:#d93025; padding:16px; background:#fce8e6;'
                f'border-radius:8px;">❌ محطة الوصول "{dest_name}" غير موجودة</div>')

    try:
        routes = optimizer.get_best_routes(src_id, dst_id, preference, top_k=3)
    except (ValueError, RuntimeError) as exc:
        return (f'<div style="color:#d93025; padding:16px; background:#fce8e6;'
                f'border-radius:8px;">❌ {exc}</div>')

    if not routes:
        return (f'<div style="color:#d93025; padding:16px; background:#fce8e6;'
                f'border-radius:8px;">❌ لا توجد مسارات متاحة</div>')

    pref_label = PREF_ARABIC.get(preference, preference)

    header = f"""
    <div style="background:linear-gradient(135deg,#667eea,#764ba2); color:#fff;
                padding:22px; border-radius:14px; margin-bottom:22px; text-align:center;">
        <h2 style="margin:0; font-size:1.5em;">🚌 أفضل 3 مسارات</h2>
        <p style="margin:8px 0 0; opacity:0.9;">
            من {source_name} إلى {dest_name} (الترتيب حسب: {pref_label})
        </p>
    </div>"""

    cards = "".join(_render_route_card(r) for r in routes)

    disclaimer = """
    <div style="background:#fff3cd; border:1px solid #ffeaa7; color:#856404;
                padding:14px; border-radius:8px; margin-top:22px;">
        <strong>📌 ملاحظة هامة:</strong>
        الوقت المتوقع يمثل زمن الرحلة الفعلي على الطريق.
        أوقات الانتظار لتغيير المواصلات داخل المواقف غير محسوبة.
    </div>"""

    return header + cards + disclaimer


# ---------------------------------------------------------------------------
# Gradio interface
# ---------------------------------------------------------------------------

CSS = """
.gradio-container {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
    direction: rtl;
}
.gr-button-primary {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    border: none !important;
}
"""

with gr.Blocks() as demo:
    # Header
    gr.HTML("""
    <div style="text-align:center;
                background:linear-gradient(135deg,#667eea,#764ba2);
                color:#fff; padding:32px; border-radius:16px; margin-bottom:28px;">
        <h1 style="margin:0; font-size:2.4em; font-weight:700;">🚌 Sikka</h1>
        <p style="margin:10px 0 0; font-size:1.15em; opacity:0.9;">
            نظام توجيه المواصلات الذكي لمصر
        </p>
    </div>""")

    # Inputs row
    with gr.Row():
        with gr.Column():
            gr.HTML('<h3 style="color:#2c3e50; margin-bottom:12px;">📍 محطة الانطلاق</h3>')
            source_dd = gr.Dropdown(
                choices=sorted_station_names,
                label="اختر محطة الانطلاق",
                filterable=True,
                interactive=True,
            )
        with gr.Column():
            gr.HTML('<h3 style="color:#2c3e50; margin-bottom:12px;">🎯 محطة الوصول</h3>')
            dest_dd = gr.Dropdown(
                choices=sorted_station_names,
                label="اختر محطة الوصول",
                filterable=True,
                interactive=True,
            )

    # Preference
    pref_radio = gr.Radio(
        choices=[
            ("💰 الأرخص", "cheapest"),
            ("⚡ الأسرع", "fastest"),
            ("⚖️ متوازن", "balanced"),
        ],
        value="balanced",
        label="تفضيل البحث",
        interactive=True,
    )

    # Search button
    search_btn = gr.Button("🔍 ابحث عن المسارات", variant="primary", size="lg")

    # Results
    gr.HTML('<h3 style="color:#2c3e50; margin:28px 0 14px;">📊 نتائج البحث</h3>')
    results_html = gr.HTML(
        value='<div style="text-align:center; color:#666; padding:40px;'
              'background:#f8f9fa; border-radius:12px;">'
              'اختر محطات الانطلاق والوصول واضغط على زر البحث لعرض أفضل المسارات</div>'
    )

    # Footer
    gr.HTML("""
    <div style="text-align:center; color:#666; margin-top:30px; padding:18px;
                background:#f8f9fa; border-radius:12px;">
        <p>🚀 <strong>Sikka AI Routing Engine</strong> — نظام ذكي لتوجيه المواصلات العامة</p>
        <p style="font-size:0.88em; margin-top:6px;">
            مدعوم بتقنية NetworkX وخوارزميات الذكاء الاصطناعي
        </p>
    </div>""")

    # Event wiring
    search_btn.click(
        fn=find_routes,
        inputs=[source_dd, dest_dd, pref_radio],
        outputs=results_html,
    )

    # Auto-search when both stations are selected
    source_dd.change(
        fn=lambda s, d, p: find_routes(s, d, p) if s and d else gr.skip(),
        inputs=[source_dd, dest_dd, pref_radio],
        outputs=results_html,
    )
    dest_dd.change(
        fn=lambda s, d, p: find_routes(s, d, p) if s and d else gr.skip(),
        inputs=[source_dd, dest_dd, pref_radio],
        outputs=results_html,
    )
    pref_radio.change(
        fn=find_routes,
        inputs=[source_dd, dest_dd, pref_radio],
        outputs=results_html,
    )

if __name__ == "__main__":
    print("\n🌐 Launching Sikka Web UI …")
    print("📍 http://localhost:7860\n")
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        inbrowser=True,
        theme=gr.themes.Soft(),
        css=CSS,
    )
