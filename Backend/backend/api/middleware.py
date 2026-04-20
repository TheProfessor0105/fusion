import json


class GlobalAuditLogMiddleware:
    MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
    EXCLUDED_URL_NAMES = {
        "update_user_roles",
        "deactivate-user",
        "delete-user",
        "manage-department-hierarchy",
        "archive-users",
        "bulk-user-operations",
        "switch-active-role",
        "deactivate-role",
        "request-emergency-access",
        "approve-emergency-access",
        "revoke-emergency-access",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if self._should_log(request, response):
            self._log_change(request, response)

        return response

    def _should_log(self, request, response):
        if request.method not in self.MUTATING_METHODS:
            return False
        if not str(request.path).startswith("/api/"):
            return False
        if response.status_code >= 400:
            return False
        if str(request.path).startswith("/api/audit-logs/"):
            return False
        resolver_match = getattr(request, "resolver_match", None)
        url_name = getattr(resolver_match, "url_name", "") if resolver_match is not None else ""
        if url_name in self.EXCLUDED_URL_NAMES:
            return False
        return True

    def _safe_json_body(self, request):
        content_type = str(request.META.get("CONTENT_TYPE", "")).lower()
        if "application/json" not in content_type:
            return {}
        try:
            raw_body = request.body.decode("utf-8") if request.body else ""
            if not raw_body:
                return {}
            parsed = json.loads(raw_body)
            return parsed if isinstance(parsed, dict) else {"payload": parsed}
        except Exception:
            return {}

    def _sanitize_value(self, value):
        if isinstance(value, dict):
            cleaned = {}
            for key, val in value.items():
                key_text = str(key).lower()
                if any(token in key_text for token in ["password", "token", "secret"]):
                    cleaned[key] = "***"
                else:
                    cleaned[key] = self._sanitize_value(val)
            return cleaned
        if isinstance(value, list):
            return [self._sanitize_value(item) for item in value]
        return value

    def _resolve_actor(self, request, body):
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            username = getattr(user, "username", "")
            if username:
                return username
        if isinstance(body.get("actor"), str) and body.get("actor").strip():
            return body.get("actor").strip()
        if isinstance(body.get("username"), str) and body.get("username").strip():
            return body.get("username").strip()
        return "system"

    def _resolve_target(self, body):
        username = body.get("username")
        if isinstance(username, str) and username.strip():
            return username.strip()

        usernames = body.get("usernames")
        if isinstance(usernames, list) and usernames:
            normalized = [str(item).strip() for item in usernames if str(item).strip()]
            if normalized:
                return ",".join(normalized[:10])
        return ""

    def _extract_username_candidates(self, request, body):
        candidates = []

        body_username = body.get("username")
        if isinstance(body_username, str) and body_username.strip():
            candidates.append(body_username.strip())

        body_usernames = body.get("usernames")
        if isinstance(body_usernames, list):
            candidates.extend([str(value).strip() for value in body_usernames if str(value).strip()])

        try:
            post_username = request.POST.get("username")
            if isinstance(post_username, str) and post_username.strip():
                candidates.append(post_username.strip())
        except Exception:
            pass

        query_username = request.GET.get("username")
        if isinstance(query_username, str) and query_username.strip():
            candidates.append(query_username.strip())

        deduped = []
        seen = set()
        for value in candidates:
            normalized = str(value).strip()
            key = normalized.lower()
            if normalized and key not in seen:
                seen.add(key)
                deduped.append(normalized)
        return deduped

    def _resolve_action(self, request):
        resolver_match = getattr(request, "resolver_match", None)
        if resolver_match is not None:
            url_name = getattr(resolver_match, "url_name", "")
            if isinstance(url_name, str) and url_name.strip():
                return url_name.strip()

        normalized_path = str(request.path).strip("/")
        if normalized_path.startswith("api/"):
            normalized_path = normalized_path[4:]
        slug = normalized_path.replace("/", "_").replace("-", "_")
        return f"{request.method.lower()}_{slug}" if slug else f"api_{request.method.lower()}"

    def _log_change(self, request, response):
        try:
            from .views import _append_audit_log, _get_active_emergency_session_for_username

            body = self._safe_json_body(request)
            actor = self._resolve_actor(request, body)
            target = self._resolve_target(body)
            action = self._resolve_action(request)
            resolver_match = getattr(request, "resolver_match", None)
            route_kwargs = getattr(resolver_match, "kwargs", {}) if resolver_match is not None else {}
            username_candidates = self._extract_username_candidates(request, body)

            emergency_session = _get_active_emergency_session_for_username(actor)
            if emergency_session is None:
                for username_candidate in username_candidates:
                    emergency_session = _get_active_emergency_session_for_username(username_candidate)
                    if emergency_session is not None:
                        break

            details = {
                "path": request.path,
                "method": request.method,
                "status": response.status_code,
                "query": dict(request.GET.items()),
                "route_kwargs": route_kwargs,
                "payload": self._sanitize_value(body),
            }

            if emergency_session is not None:
                details.update(
                    {
                        "emergency_enhanced_logging": True,
                        "emergency_session_id": emergency_session.get("id"),
                        "emergency_username": emergency_session.get("username"),
                        "emergency_requested_role": emergency_session.get("requested_role"),
                        "emergency_status": emergency_session.get("status"),
                    }
                )

            _append_audit_log(
                action=action,
                actor=actor,
                target=target,
                details=details,
            )
        except Exception:
            return
