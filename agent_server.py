import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.getenv("AGENT_HOST", "127.0.0.1")
PORT = int(os.getenv("AGENT_PORT", "8010"))
SERVICE_NAME = "xinocks-agent"
BUILD_MODE = os.getenv("BUILD_MODE", "deep")


def build_health_payload():
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "build_mode": BUILD_MODE,
        "languages": [
            {"name": "Python", "category": "runtime"},
            {"name": "Django", "category": "framework"},
            {"name": "Azure", "category": "cloud"},
            {"name": "HTML/CSS/JS", "category": "frontend"},
        ],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def build_branch_grade_matrix():
    return {
        "current": "0.4",
        "next_target": "0.5",
        "grade_map": {
            "foundation-core": "0.1",
            "foundation-extensions": "0.2",
            "build-plan-variants": "0.3",
            "build-model-grade": "0.4",
            "build-experimental": "0.5",
            "production-ready": "1.0"
        },
        "next_step": {
            "branch": "build-experimental",
            "grade": "0.5",
            "focus": ["feature experiments", "modular expansion", "prototype validation"]
        }
    }


def build_next_target_payload():
    return {
        "branch": "build-experimental",
        "grade": "0.5",
        "workstreams": [
            {
                "name": "market-foundation",
                "status": "protected",
                "scope": "preserve the current storefront and subscription flow"
            },
            {
                "name": "plan-variations",
                "status": "ready",
                "scope": "define reusable source and plan variation boundaries"
            },
            {
                "name": "build-metadata",
                "status": "active",
                "scope": "expose branch, grade, and readiness information"
            },
            {
                "name": "experimental-builds",
                "status": "gated",
                "scope": "validate prototypes without changing the foundation"
            }
        ],
        "acceptance_checks": [
            "market tests remain green",
            "plan variants remain available through the API",
            "experimental work stays outside the live storefront"
        ]
    }


def build_branch_plan_payload():
    branch_grade_matrix = build_branch_grade_matrix()
    next_target = build_next_target_payload()
    return {
        "concept": "market-and-future-plan-variations",
        "sources": ["market", "future-plans", "experimental"],
        "status": "ready",
        "branch_ladder": [
            {"name": "foundation-core", "grade": "0.1", "purpose": "preserve and stabilize the current marketplace baseline"},
            {"name": "foundation-extensions", "grade": "0.2", "purpose": "add reusable modules, abstractions, and shared metadata"},
            {"name": "build-plan-variants", "grade": "0.3", "purpose": "define the source and plan variation layer for future product growth"},
            {"name": "build-model-grade", "grade": "0.4", "purpose": "introduce version-grade numbering and build maturity tracking"},
            {"name": "build-experimental", "grade": "0.5", "purpose": "test new product ideas without destabilizing the foundation"}
        ],
        "model_version_grade": {
            "current": branch_grade_matrix["current"],
            "target": branch_grade_matrix["next_target"],
            "scale": ["0.1", "0.2", "0.3", "0.4", "0.5", "1.0"],
            "description": "lightweight maturity tracking for foundation and expansion work"
        },
        "branch_grade_matrix": branch_grade_matrix,
        "next_build_target": next_target,
        "adaptation_abilities": [
            "market_pressure_response",
            "flow_scaling",
            "adaptive_rebalance"
        ],
        "user_choice_concept": {
            "mode": "selectable",
            "options": ["auto", "manual", "guided"],
            "default": "guided"
        },
        "user_choice_mode_for_all_choices": {
            "mode": "selectable",
            "applies_to": ["adaptation", "tokenization", "flow_scale", "response_style"],
            "default": "guided"
        },
        "fire_base_build_point": {
            "mode": "printable",
            "for_user_desires": True,
            "output_style": "clear_summary"
        },
        "user_mode": {
            "mode": "selectable",
            "options": ["standard", "adaptive", "guided"],
            "default": "guided"
        },
        "super_end_to_end_response": {
            "mode": "resilient",
            "features": [
                "response_resistant",
                "task_management",
                "reasoning"
            ],
            "default": "guided"
        },
        "agi_build_feature": {
            "mode": "max_potential",
            "feature_grade": "advanced",
            "focus": ["scaling", "reasoning", "adaptation"]
        },
        "tokenization_response": {
            "mode": "optional",
            "when_needed": True,
            "format": "structured_tokens"
        },
        "market_pressure_flow_scale": {
            "mode": "adaptive",
            "levels": ["low", "medium", "high", "critical"],
            "default": "medium"
        },
    }


class AgentHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in {"/", "/health", "/healthz"}:
            self._send_json(200, build_health_payload())
            return
        if self.path == "/info":
            self._send_json(200, {
                "service": SERVICE_NAME,
                "message": "Xinocks agent server ready for Foundry Toolkit Agent Inspector",
                "build_mode": BUILD_MODE,
                "features": ["health", "info", "build", "message"],
                "languages": [
                    {"name": "Python", "category": "runtime"},
                    {"name": "Django", "category": "framework"},
                    {"name": "Azure", "category": "cloud"},
                    {"name": "HTML/CSS/JS", "category": "frontend"},
                ],
            })
            return
        if self.path == "/build":
            self._send_json(200, {
                "service": SERVICE_NAME,
                "build_mode": BUILD_MODE,
                "status": "ready",
                "checks": ["server", "health_endpoint", "debug_profile"],
                "languages": [
                    {"name": "Python", "category": "runtime"},
                    {"name": "Django", "category": "framework"},
                    {"name": "Azure", "category": "cloud"},
                    {"name": "HTML/CSS/JS", "category": "frontend"},
                ],
                "branch_plan": build_branch_plan_payload(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return
        if self.path == "/plan-variants":
            self._send_json(200, build_branch_plan_payload())
            return
        self._send_json(404, {"error": "Not Found"})

    def do_POST(self):
        if self.path == "/message":
            content_length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(content_length).decode("utf-8") or "{}"
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                payload = {"raw": body}
            self._send_json(200, {
                "status": "received",
                "service": SERVICE_NAME,
                "build_mode": BUILD_MODE,
                "payload": payload,
            })
            return
        self._send_json(404, {"error": "Not Found"})

    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def main():
    server = ThreadingHTTPServer((HOST, PORT), AgentHandler)
    print(f"{SERVICE_NAME} listening on http://{HOST}:{PORT} in {BUILD_MODE} mode")
    server.serve_forever()


if __name__ == "__main__":
    main()
