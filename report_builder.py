from jinja2 import Template

SEVERITY_COLORS = {
    "Low": "#22c55e",
    "Medium": "#f59e0b",
    "High": "#ef4444",
    "Critical": "#7c3aed",
    "Not Available": "#6b7280"
}

PRIORITY_COLORS = {
    "Immediate": "#ef4444",
    "Short-term": "#f59e0b",
    "Long-term": "#22c55e"
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>DDR Report</title>
<style>
  body { font-family: Arial, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 20px; color: #1a1a1a; }
  h1 { color: #1e3a5f; border-bottom: 3px solid #1e3a5f; padding-bottom: 10px; }
  h2 { color: #1e3a5f; margin-top: 40px; border-left: 4px solid #1e3a5f; padding-left: 12px; }
  h3 { color: #374151; margin-top: 20px; }
  .section { background: #f9fafb; border-radius: 8px; padding: 20px; margin: 16px 0; }
  .badge { display: inline-block; padding: 3px 10px; border-radius: 12px; color: white; font-size: 12px; font-weight: bold; }
  .observation-card { background: white; border: 1px solid #e5e7eb; border-radius: 8px; padding: 16px; margin: 12px 0; }
  .observation-card img { max-width: 100%; border-radius: 6px; margin-top: 12px; border: 1px solid #e5e7eb; }
  .action-card { background: white; border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px; margin: 10px 0; }
  .missing { background: #fef3c7; border-left: 4px solid #f59e0b; padding: 12px 16px; border-radius: 4px; }
  .meta { color: #6b7280; font-size: 13px; margin-bottom: 4px; }
  table { width: 100%; border-collapse: collapse; }
  td, th { padding: 10px 14px; border: 1px solid #e5e7eb; text-align: left; font-size: 14px; }
  th { background: #1e3a5f; color: white; }
  tr:nth-child(even) { background: #f3f4f6; }
  .no-image { color: #9ca3af; font-style: italic; font-size: 13px; }
</style>
</head>
<body>

<h1>Detailed Diagnostic Report (DDR)</h1>

<!-- 1. Property Issue Summary -->
<h2>1. Property Issue Summary</h2>
<div class="section">
  <p>{{ ddr.property_issue_summary }}</p>
</div>

<!-- 2. Area-wise Observations -->
<h2>2. Area-wise Observations</h2>
{% for obs in ddr.area_wise_observations %}
<div class="observation-card">
  <h3>{{ obs.area }}</h3>
  <p class="meta">
    Severity: <span class="badge" style="background:{{ severity_colors[obs.severity] }}">{{ obs.severity }}</span>
    &nbsp; Source: <strong>{{ obs.source }}</strong>
  </p>
  <p>{{ obs.observation }}</p>

  <!-- images matched to this area -->
  {% if obs.images %}
    {% for img in obs.images %}
      <img src="data:image/{{ img.ext }};base64,{{ img.b64 }}" alt="Observation image from page {{ img.page }}" />
      <p class="meta">Image from page {{ img.page }}</p>
    {% endfor %}
  {% else %}
    <p class="no-image">Image Not Available</p>
  {% endif %}
</div>
{% endfor %}

<!-- 3. Probable Root Cause -->
<h2>3. Probable Root Cause</h2>
<div class="section"><p>{{ ddr.probable_root_cause }}</p></div>

<!-- 4. Severity Assessment -->
<h2>4. Severity Assessment</h2>
<div class="section">
  <p>
    <strong>Overall Severity:</strong>
    <span class="badge" style="background:{{ severity_colors[ddr.severity_assessment.overall_severity] }}">
      {{ ddr.severity_assessment.overall_severity }}
    </span>
  </p>
  <p>{{ ddr.severity_assessment.reasoning }}</p>
</div>

<!-- 5. Recommended Actions -->
<h2>5. Recommended Actions</h2>
{% for action in ddr.recommended_actions %}
<div class="action-card">
  <p class="meta">
    Priority: <span class="badge" style="background:{{ priority_colors[action.priority] }}">{{ action.priority }}</span>
    &nbsp; Area: <strong>{{ action.area }}</strong>
  </p>
  <p>{{ action.action }}</p>
</div>
{% endfor %}

<!-- 6. Additional Notes -->
<h2>6. Additional Notes</h2>
<div class="section"><p>{{ ddr.additional_notes }}</p></div>

<!-- 7. Missing or Unclear Information -->
<h2>7. Missing or Unclear Information</h2>
<div class="missing"><p>{{ ddr.missing_or_unclear }}</p></div>

</body>
</html>
"""


def assign_images_to_observations(observations: list, inspection_images: list, thermal_images: list) -> list:
    """
    Heuristic: distribute images across observations by order.
    Inspection images → Inspection/Both sourced observations
    Thermal images → Thermal/Both sourced observations
    Each image assigned to at most one observation.
    """
    insp_imgs = list(inspection_images)
    therm_imgs = list(thermal_images)

    for obs in observations:
        obs["images"] = []
        source = obs.get("source", "")
        if source in ("Inspection", "Both") and insp_imgs:
            obs["images"].append(insp_imgs.pop(0))
        if source in ("Thermal", "Both") and therm_imgs:
            obs["images"].append(therm_imgs.pop(0))

    return observations


def build_report(ddr: dict, inspection_images: list, thermal_images: list) -> str:
    """Render the final HTML report string."""

    # attach images to observations
    ddr["area_wise_observations"] = assign_images_to_observations(
        ddr.get("area_wise_observations", []),
        inspection_images,
        thermal_images
    )

    template = Template(HTML_TEMPLATE)
    html = template.render(
        ddr=ddr,
        severity_colors=SEVERITY_COLORS,
        priority_colors=PRIORITY_COLORS
    )
    return html