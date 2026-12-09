"""Workspace policy shared by route guards, response scopes, and the browser."""

ROLES = {
    "admin": "Administrator",
    "analyst": "Investment Analyst",
    "manager": "Fund Manager",
    "relations": "Investor Relations",
    "hr": "HR Manager",
}

PAGES = {
    "/dashboard": "workspace",
    "/funds": "fund.read",
    "/discovery": "research.read",
    "/investors": "investor.read",
    "/ranking": "investor.read",
    "/outreach": "outreach.read",
    "/approvals": "outreach.read",
    "/voice": "voice.read",
    "/relationships": "relationship.read",
    "/team": "team.read",
    "/analytics": "workspace",
    "/reports": "workspace",
    "/research": "investor.read",
    "/evaluation": "evaluation.read",
    "/audit": "audit.read",
    "/settings": "workspace",
}

INVESTMENT = {"fund.read", "research.read", "investor.read", "relationship.read"}
RESEARCH = {"research.run", "research.export", "evaluation.read", "analytics.live"}
ENGAGEMENT = {"outreach.read", "voice.read", "relationship.edit", "safety.opt_out", "analytics.practice"}
OPERATIONS = {"team.read", "team.all", "team.edit", "analytics.synthetic"}

GRANTS = {
    "analyst": INVESTMENT | RESEARCH,
    "manager": INVESTMENT | RESEARCH | ENGAGEMENT | {"fund.edit", "research.cancel_any", "outreach.approve", "team.read", "audit.read"},
    "relations": INVESTMENT | ENGAGEMENT | {"outreach.edit", "outreach.execute", "voice.execute"},
    "hr": OPERATIONS,
    "admin": INVESTMENT | RESEARCH | ENGAGEMENT | OPERATIONS | {
        "fund.edit", "research.cancel_any", "outreach.approve", "outreach.edit", "outreach.execute", "voice.execute",
        "audit.read", "audit.all", "safety.exclude", "source.download",
    },
}

FUND_TEAM = ("Fund Management", "Investment Research")


def allows(user, permission):
    if permission == "workspace":
        return user["role"] in GRANTS
    return permission in GRANTS.get(user["role"], ())


def analytics_sources(user):
    return [source for source in ("synthetic", "live", "practice") if allows(user, f"analytics.{source}")]


def profile(user):
    return {
        **user,
        "role_label": ROLES[user["role"]],
        "permissions": sorted(GRANTS[user["role"]]),
        "pages": [path for path, permission in PAGES.items() if allows(user, permission)],
        "analytics_sources": analytics_sources(user),
    }
