# Research Collection Platform

A consent-gated, task-matched behavioural interaction research platform.

## Status

Scaffold in progress. No human-subject data collection should begin until the applicable ethics board approves the protocol and consent materials.

## Components

- `apps/web`: participant task interface and local event capture.
- `services/api`: FastAPI ingestion and health endpoints.
- `docs`: protocol, data dictionary, and operational notes.

## Data integrity

Synthetic events are for software tests only and must never be represented as participant observations. Raw typed text is not collected; keyboard events are reduced to event type and timing metadata.

## Development

See component READMEs for setup instructions.