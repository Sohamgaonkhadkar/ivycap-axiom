# Architecture

A single FastAPI process owns the API, the research scheduler and the React application build. SQLite persists funds, research jobs, citations, actions, communications and operations. Research uses a bounded explicit stage flow. External content is parsed as data. Deterministic services own candidate scoring, permissions and communication execution.
