# Designing Traceable Settlement Workflows Across Digital-Asset Services

> **Public-safe note:** I have generalized implementation details and excluded endpoints, credentials, customer identities, issue IDs, and internal topology.

## Quick Facts

- **Role:** Team Lead / Software Engineer, with hands-on architecture and implementation ownership in Trading
- **Company and domain:** Savoy, digital asset management platform
- **Timeline:** June 2025 to present
- **Selected stack:** Java, Spring Boot, TypeScript, and NestJS
- **Team size:** Not disclosed
- **Scope:** Led Trading architecture and implementation; contributed to Custody and Payment services

## Overview

At Savoy, I led architecture and implementation for the Trading service. I unified RFQ/OTC trading, currency conversion, manual booking, and multi-step settlement workflows in Java and Spring Boot.

Trading also needed dependable contracts with Custody, Payment, venue, ledger, and fee services. I designed those Trading-side integrations around idempotency, optimistic locking, transfer correlation, retries, circuit breakers, and version-safe contracts. I also built activity and recovery capabilities to provide traceable settlement state and concrete paths for incident handling.

My ownership centered on Trading. I contributed to the NestJS-based Custody and Payment services where cross-service delivery required access controls, OTP/2FA, PII protection, compliance screening, transactional outbox processing, dead-letter recovery, or audit histories.

## Problem

Settlement work spans several steps and service boundaries. A trade may begin through an RFQ/OTC flow, currency conversion, or manual booking before downstream services process the settlement. Teams need explicit behavior at each boundary; otherwise, retries, concurrent updates, contract changes, and partial failures can create duplicate work or unclear state.

Savoy also operates regulated workflows. Engineers and operators need to identify who performed an action, follow one transfer across service calls, recover failed work, and reconcile system state. The architecture had to support those needs while service contracts continued to evolve.

## Constraints

- **Distributed ownership:** Trading depended on Custody, Payment, venue, ledger, and fee services, each with its own responsibilities and contract surface.
- **State integrity:** Concurrent updates and repeated delivery required idempotency, optimistic locking, and transfer correlation.
- **Failure recovery:** The platform needed retry and circuit-breaker behavior, replay records, dead-letter recovery, and reconciliation paths.
- **Regulated operations:** Activity histories needed actor attribution and correlation tracing. Custody and Payment work also covered access control, OTP/2FA, PII protection, and compliance screening.
- **Contract evolution:** Integrations needed version-safe contracts so teams could change services without losing control of settlement state.

## Process and Decisions

### Define the Trading workflow boundary

I treated Trading as the owner of trade workflow orchestration. I brought RFQ/OTC flows, currency conversion, manual booking, and multi-step settlement into one service boundary. I used that boundary to manage workflow state and integration handoffs consistently.

### Make integration behavior explicit

I designed Trading contracts with idempotency and transfer correlation so repeated requests could refer to the same business operation. Optimistic locking protected state from conflicting updates. Retry and circuit-breaker patterns addressed transient dependency failures, while version-safe contracts supported service evolution.

I made failure behavior part of each integration contract. Engineers could reason about request identity, concurrent state changes, dependency failure, and contract versions during design and review.

### Build audit and recovery into delivery

I built actor-attributed activity logs and correlation tracing to connect workflow actions with settlement state. I recorded failed work in failure-replay ledgers and used reconciliation APIs to compare and repair state after incidents or integration failures.

### Respect service ownership

I led the Trading architecture and implementation. For Custody and Payment, I contributed within the existing NestJS services and their regulated workflow controls. This split kept responsibility clear while supporting cross-service contracts and handoffs.

### Use quality gates for AI-assisted development

I drove an AI-assisted SDLC based on repository context and phased architecture plans. I used test-first delivery, automated quality gates, adversarial code review, and cross-service contract handoffs to check implementation against the agreed architecture.

## Solution

| Area | Contribution | Delivered capability |
| --- | --- | --- |
| Trading workflows | Led architecture and implementation | Unified RFQ/OTC, currency conversion, manual booking, and multi-step settlement workflows in Java and Spring Boot |
| Trading integrations | Designed contracts from Trading | Added idempotency, optimistic locking, transfer correlation, retries, circuit breakers, and version-safe contracts for service handoffs |
| Audit and recovery | Built within the settlement workflow | Added actor-attributed activity logs, correlation tracing, failure-replay ledgers, and reconciliation APIs |
| Custody and Payment | Contributed to NestJS services | Supported access controls, OTP/2FA, PII protection, compliance screening, transactional outbox processing, dead-letter recovery, and audit histories |
| Delivery process | Drove the AI-assisted SDLC | Used repository context, phased plans, test-first delivery, quality gates, adversarial review, and contract handoffs |

## Outcomes

- I unified four trade and settlement workflow types under the Trading architecture and implementation.
- I added integration controls for duplicate delivery, conflicting updates, transient failures, transfer correlation, and contract evolution.
- I built actor-attributed logs and correlation traces to strengthen auditability across settlement states.
- I built failure-replay ledgers and reconciliation APIs to strengthen incident recovery and data integrity.
- I contributed Custody and Payment controls for security, compliance, transactional outbox processing, dead-letter recovery, and audit histories.

These outcomes describe verified engineering changes. I chose to omit scale and SLA metrics because the public record does not contain them.

## Learnings

### Contracts and recovery

Cross-service contracts need clear rules for request identity, concurrent updates, retry behavior, and version changes. I define those rules during architecture work so implementation and review share a basis for handling failure cases. I pair activity logs and traces for investigation with replay ledgers and reconciliation APIs for repair, connecting incident diagnosis with a concrete recovery path.

### AI constraints and ownership

I ground AI assistance in repository context and phased architecture plans, then check implementation with tests, quality gates, and adversarial review before cross-service handoff. My leadership covers Trading architecture and implementation. I describe Custody and Payment work as contributions, preserving the boundary between direct ownership and cross-service collaboration.

## Discussion Prompts

- Explain how Trading separated workflow orchestration from downstream service responsibilities.
- Walk through the placement of idempotency, optimistic locking, retries, and circuit breakers across a settlement flow.
- Describe how actor attribution, correlation tracing, failure replay, and reconciliation supported incident handling.
- Discuss how version-safe contracts reduced risk during cross-service changes.
- Show how repository context, test-first delivery, quality gates, and adversarial review shaped the AI-assisted SDLC.
- Compare the responsibilities you led in Trading with the contributions you made to Custody and Payment.
