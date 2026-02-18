"""
Report Generator Module

Creates self-contained HTML reports with embedded visualizations.

Real-world analogy: Like a medical report that combines test results, imaging,
diagnosis, and treatment recommendations in one document patients can understand.
"""

from jinja2 import Template
from datetime import datetime
from typing import Dict, List, Optional
import json
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Adversarial Robustness Report - {{ model_name }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            border-radius: 8px;
        }
        header {
            border-bottom: 4px solid #2E86AB;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }
        h1 {
            color: #2E86AB;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        h2 {
            color: #2E86AB;
            font-size: 1.8em;
            margin-top: 40px;
            margin-bottom: 20px;
            border-bottom: 2px solid #eee;
            padding-bottom: 10px;
        }
        h3 {
            color: #555;
            font-size: 1.3em;
            margin-top: 25px;
            margin-bottom: 15px;
        }
        .metadata {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
            padding: 20px;
            background: #f9f9f9;
            border-radius: 5px;
        }
        .metadata-item {
            padding: 10px;
        }
        .metadata-item strong {
            display: block;
            color: #666;
            font-size: 0.9em;
            margin-bottom: 5px;
        }
        .grade-display {
            text-align: center;
            padding: 40px;
            margin: 30px 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 10px;
        }
        .grade-letter {
            font-size: 5em;
            font-weight: bold;
            margin-bottom: 10px;
        }
        .grade-a { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
        .grade-b { background: linear-gradient(135deg, #3494E6 0%, #EC6EAD 100%); }
        .grade-c { background: linear-gradient(135deg, #FA8BFF 0%, #2BD2FF 100%); }
        .grade-d { background: linear-gradient(135deg, #f12711 0%, #f5af19 100%); }
        
        .chart-container {
            margin: 30px 0;
            text-align: center;
        }
        .chart-container img {
            max-width: 100%;
            height: auto;
            border-radius: 5px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .leaderboard {
            margin: 20px 0;
        }
        .leaderboard-item {
            display: flex;
            align-items: center;
            padding: 15px;
            margin: 10px 0;
            background: #f9f9f9;
            border-left: 4px solid #2E86AB;
            border-radius: 5px;
            transition: transform 0.2s;
        }
        .leaderboard-item:hover {
            transform: translateX(5px);
        }
        .rank {
            font-size: 2em;
            font-weight: bold;
            color: #2E86AB;
            min-width: 60px;
        }
        .attack-info {
            flex-grow: 1;
        }
        .attack-name {
            font-weight: bold;
            font-size: 1.1em;
            margin-bottom: 5px;
        }
        .severity-bar {
            width: 100%;
            height: 20px;
            background: #eee;
            border-radius: 10px;
            overflow: hidden;
            margin-top: 5px;
        }
        .severity-fill {
            height: 100%;
            background: linear-gradient(90deg, #11998e 0%, #f12711 100%);
            transition: width 0.3s;
        }
        
        .failure-passport {
            background: #fff;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        .passport-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }
        .passport-badge {
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }
        .badge-flip { background: #ffebee; color: #c62828; }
        .badge-hold { background: #e8f5e9; color: #2e7d32; }
        .text-comparison {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin: 15px 0;
        }
        .text-box {
            padding: 15px;
            background: #f5f5f5;
            border-radius: 5px;
            border-left: 4px solid #2E86AB;
        }
        .text-box h4 {
            color: #2E86AB;
            margin-bottom: 10px;
            font-size: 0.9em;
        }
        .prediction-info {
            display: flex;
            justify-content: space-between;
            margin: 10px 0;
            padding: 10px;
            background: #f9f9f9;
            border-radius: 5px;
        }
        
        .explanation-box {
            background: #fff3e0;
            border-left: 4px solid #ff9800;
            padding: 15px;
            margin: 15px 0;
            border-radius: 5px;
        }
        .explanation-box strong {
            color: #e65100;
            display: block;
            margin-bottom: 10px;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background: #2E86AB;
            color: white;
            font-weight: bold;
        }
        tr:hover {
            background: #f5f5f5;
        }
        
        .footer {
            margin-top: 50px;
            padding-top: 20px;
            border-top: 2px solid #eee;
            text-align: center;
            color: #999;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🛡️ Adversarial Robustness Report</h1>
            <p style="font-size: 1.2em; color: #666;">Model: <strong>{{ model_name }}</strong></p>
        </header>
        
        <div class="metadata">
            <div class="metadata-item">
                <strong>Task Type</strong>
                <div>{{ task }}</div>
            </div>
            <div class="metadata-item">
                <strong>Dataset Size</strong>
                <div>{{ dataset_size }} examples</div>
            </div>
            <div class="metadata-item">
                <strong>Attack Types</strong>
                <div>{{ attack_types|length }} attacks</div>
            </div>
            <div class="metadata-item">
                <strong>Generated</strong>
                <div>{{ timestamp }}</div>
            </div>
        </div>
        
        <div class="grade-display grade-{{ overall_grade|lower }}">
            <div class="grade-letter">{{ overall_grade }}</div>
            <div style="font-size: 1.5em;">{{ classification }}</div>
            <div style="font-size: 1.1em; margin-top: 10px; opacity: 0.9;">
                Overall Severity: {{ "%.3f"|format(overall_severity) }}
            </div>
        </div>
        
        {% if radar_chart %}
        <h2>📊 Robustness Overview</h2>
        <div class="chart-container">
            <img src="data:image/png;base64,{{ radar_chart }}" alt="Robustness Radar Chart">
        </div>
        {% endif %}
        
        <h2>🎯 Vulnerability Leaderboard</h2>
        <p>Attacks ranked by severity (most dangerous first):</p>
        <div class="leaderboard">
            {% for attack in leaderboard %}
            <div class="leaderboard-item">
                <div class="rank">#{{ attack.rank }}</div>
                <div class="attack-info">
                    <div class="attack-name">{{ attack.attack_type }}</div>
                    <div>
                        Severity: {{ "%.3f"|format(attack.severity_score) }} | 
                        Flip Rate: {{ "%.1f"|format(attack.flip_rate * 100) }}% |
                        <strong>{{ attack.classification }}</strong>
                    </div>
                    <div class="severity-bar">
                        <div class="severity-fill" style="width: {{ (attack.severity_score * 100)|int }}%"></div>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
        
        {% if explain %}
        <h2>💡 Plain-English Failure Explanations</h2>
        {% for example in top_failures %}
        <div class="explanation-box">
            <strong>{{ example.failure_mode_name }}</strong>
            <p>{{ example.explanation }}</p>
        </div>
        {% endfor %}
        {% endif %}
        
        {% if failure_passports %}
        <h2>🔍 Failure Passport Cards</h2>
        <p>Top-{{ top_k }} most vulnerable examples:</p>
        {% for passport in failure_passports %}
        <div class="failure-passport">
            <div class="passport-header">
                <h3 style="margin: 0;">Example #{{ passport.example_id }}</h3>
                <span class="passport-badge badge-{{ 'flip' if passport.flipped else 'hold' }}">
                    {{ 'FLIPPED' if passport.flipped else 'HELD' }}
                </span>
            </div>
            
            <div class="text-comparison">
                <div class="text-box">
                    <h4>Original Input</h4>
                    <p>{{ passport.clean_text[:200] }}...</p>
                </div>
                <div class="text-box">
                    <h4>Adversarial Input</h4>
                    <p>{{ passport.adv_text[:200] }}...</p>
                </div>
            </div>
            
            <div class="prediction-info">
                <div>
                    <strong>Clean Prediction:</strong> {{ passport.clean_label }} 
                    ({{ "%.2f"|format(passport.clean_conf * 100) }}%)
                </div>
                <div>
                    <strong>Adversarial Prediction:</strong> {{ passport.adv_label }} 
                    ({{ "%.2f"|format(passport.adv_conf * 100) }}%)
                </div>
            </div>
            
            <div style="margin-top: 10px;">
                <strong>Attack Type:</strong> {{ passport.attack_type }} | 
                <strong>Failure Mode:</strong> {{ passport.failure_mode }}
            </div>
            
            {% if passport.critical_tokens %}
            <div style="margin-top: 10px;">
                <strong>Critical Tokens:</strong> {{ passport.critical_tokens|join(', ') }}
            </div>
            {% endif %}
        </div>
        {% endfor %}
        {% endif %}
        
        {% if degradation_curve %}
        <h2>📉 Confidence Degradation Analysis</h2>
        <div class="chart-container">
            <img src="data:image/png;base64,{{ degradation_curve }}" alt="Confidence Degradation Curve">
        </div>
        {% endif %}
        
        {% if attack_matrix %}
        <h2>🎲 Attack Success Matrix</h2>
        <div class="chart-container">
            <img src="data:image/png;base64,{{ attack_matrix }}" alt="Attack Success Matrix">
        </div>
        {% endif %}
        
        {% if sensitivity_heatmap %}
        <h2>🔥 Token Sensitivity Analysis</h2>
        <div class="chart-container">
            <img src="data:image/png;base64,{{ sensitivity_heatmap }}" alt="Token Sensitivity Heatmap">
        </div>
        {% endif %}
        
        {% if stability_curve %}
        <h2>📐 Semantic Stability</h2>
        <div class="chart-container">
            <img src="data:image/png;base64,{{ stability_curve }}" alt="Semantic Stability Curve">
        </div>
        {% endif %}
        
        <h2>📋 Full Results Appendix</h2>
        <table>
            <thead>
                <tr>
                    <th>Attack Type</th>
                    <th>Severity Score</th>
                    <th>Flip Rate</th>
                    <th>Conf. Degradation</th>
                    <th>Classification</th>
                </tr>
            </thead>
            <tbody>
                {% for attack in leaderboard %}
                <tr>
                    <td>{{ attack.attack_type }}</td>
                    <td>{{ "%.3f"|format(attack.severity_score) }}</td>
                    <td>{{ "%.1f"|format(attack.flip_rate * 100) }}%</td>
                    <td>{{ "%.3f"|format(attack.confidence_degradation) }}</td>
                    <td>{{ attack.classification }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        
        <div class="footer">
            <p>Generated by Adversarial Robustness Probe v1.0</p>
            <p>{{ timestamp }}</p>
        </div>
    </div>
</body>
</html>
"""


def generate_html_report(
    model_name: str,
    task: str,
    dataset_size: int,
    attack_types: List[str],
    overall_grade: str,
    overall_severity: float,
    classification: str,
    leaderboard: List[Dict],
    radar_chart: Optional[str] = None,
    degradation_curve: Optional[str] = None,
    attack_matrix: Optional[str] = None,
    sensitivity_heatmap: Optional[str] = None,
    stability_curve: Optional[str] = None,
    failure_passports: Optional[List[Dict]] = None,
    top_failures: Optional[List[Dict]] = None,
    explain: bool = False,
    top_k: int = 10
) -> str:
    """
    Generate self-contained HTML report.
    
    Real-world analogy: Like a credit report that combines scores, payment history,
    and explanations in one document - comprehensive yet understandable.
    
    Args:
        All visualization and scoring outputs
        
    Returns:
        HTML string
    """
    template = Template(HTML_TEMPLATE)
    
    html = template.render(
        model_name=model_name,
        task=task,
        dataset_size=dataset_size,
        attack_types=attack_types,
        overall_grade=overall_grade,
        overall_severity=overall_severity,
        classification=classification,
        leaderboard=leaderboard,
        radar_chart=radar_chart,
        degradation_curve=degradation_curve,
        attack_matrix=attack_matrix,
        sensitivity_heatmap=sensitivity_heatmap,
        stability_curve=stability_curve,
        failure_passports=failure_passports,
        top_failures=top_failures,
        explain=explain,
        top_k=top_k,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    
    logger.info("Generated HTML report")
    return html


def save_report(html: str, output_path: str):
    """Save HTML report to file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    logger.info(f"Report saved to: {output_path}")
