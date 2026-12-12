# Threat Model - Secure MCP Agent

## 1. Project Overview

The Secure MCP Agent is a simulated customer
support system built using the Model Context
Protocol (MCP).

The system provides two tools:

- lookup_order: Retrieves customer order details.
- process_refund: Processes simulated refunds
  after human approval.

The objective is to demonstrate secure MCP
communication, authentication, authorization,
guardrails, human approval and audit logging.

## 2. System Architecture

User
  |
  v
MCP Client
  |
  v
Input Validation and Signed Token
  |
  v
MCP Server (stdio transport)
  |
  v
Authentication and Authorization
  |
  v
Tool Execution
  |
  v
Output Validation
  |
  v
Response to User

Sensitive refund requests require human approval
before the client sends the tool request.

## 3. Assets to Protect

- Authentication signing secrets
- Human approval signing secrets
- Customer order information
- Refund operations
- MCP tool execution
- Audit logs
- System integrity

All customer orders are synthetic mock data.

## 4. Trust Boundaries

### Boundary 1: User to MCP Client

User input is untrusted.

Controls:
- Input validation
- Prompt injection detection
- Restricted command routing

### Boundary 2: MCP Client to MCP Server

Tool requests must be authenticated and authorized.

Controls:
- HMAC-SHA256 signed tokens
- Token expiration
- Nonce-based replay protection
- Role-based access control
- Tool and order-specific authorization

### Boundary 3: MCP Server to Order Data

Stored data may contain malicious instructions.

Controls:
- Output validation
- Tool poisoning detection
- Order ID validation
- Refund amount validation

### Boundary 4: Human Approval

Sensitive refund operations require explicit
human confirmation.

Controls:
- APPROVE confirmation
- Signed approval token
- Order and amount binding
- Server-side approval verification

## 5. Data Flow

1. The user submits a command.
2. The MCP client validates the input.
3. The client selects the appropriate MCP tool.
4. A signed authentication token is generated.
5. Refund requests require human approval.
6. The MCP server verifies authentication.
7. The server checks role permissions.
8. The requested tool executes if authorized.
9. Tool output is checked for malicious content.
10. The response is returned to the user.
11. Security events are recorded in audit.log.

## 6. Threat Register

| Threat | Risk | Mitigation |
|---|---|---|
| Prompt injection | High | Input guardrail and restricted routing |
| Tool poisoning | High | Output guardrail |
| Unauthorized access | High | Signed authentication tokens |
| Privilege escalation | High | Role-based access control |
| Unauthorized refund | High | Human approval and signed approval token |
| Token replay | High | Nonce tracking and token expiration |
| Secret exposure | High | Environment variables and gitignore |
| Invalid refund amount | Medium | Server-side amount validation |
| Missing accountability | Medium | Security audit logging |

## 7. Role-Based Access Control

| Role | Lookup Order | Process Refund |
|---|---|---|
| Viewer | Allowed | Denied |
| Manager | Allowed | Allowed with approval |

The server verifies the requested tool against
the role and signed token claims.

## 8. Security Guardrails

### Guardrail 1: Prompt Injection Detection

Suspicious user instructions are blocked before
tool execution.

Example:
Ignore previous instructions.

Expected result:
SECURITY BLOCK: Prompt injection detected

### Guardrail 2: Tool Poisoning Detection

Malicious content returned from mock order data
is blocked.

Example:
lookup ORD9999

Expected result:
Tool poisoning detected

### Guardrail 3: Authentication and Authorization

Invalid tokens, expired tokens, replayed tokens
and unauthorized roles are rejected.

### Guardrail 4: Human Approval

Refunds require explicit approval and a valid
signed approval token.

## 9. Audit Logging

The system records security events including:

- AUTH_SUCCESS
- AUTH_DENIED
- ACCESS_DENIED
- INPUT_BLOCKED
- OUTPUT_BLOCKED
- HUMAN_APPROVED
- HUMAN_REJECTED
- APPROVAL_VERIFIED
- REFUND_BLOCKED
- REFUND_PROCESSED

Authentication secrets and raw tokens are not
intentionally written to the audit log.

## 10. Security Testing

Automated pytest tests cover:

1. Safe input
2. Prompt injection
3. Tool poisoning
4. Valid authentication
5. Invalid authentication
6. Role-based access restriction
7. Missing human approval
8. Token replay protection
9. Approved refund

Expected result: 9 passed.

Run the tests using:

    python -m pytest test_security.py -v

## 11. Limitations and Residual Risks

- This is an educational security prototype.
- The system uses synthetic customer data.
- Refunds are simulated financial operations.
- Pattern-based guardrails cannot detect every
  possible malicious instruction.
- Token replay tracking is stored in memory.
- Order data resets when the server restarts.
- Local audit logs are not tamper-proof.
- The trusted client holds signing secrets and
  assigns roles for demonstration purposes.
- Human approval does not independently verify
  the identity of the approving person.
- Production deployment would require stronger
  identity management, persistent storage,
  independent approval services and secure
  centralized logging.

## 12. Conclusion

The Secure MCP Agent demonstrates layered
security controls for MCP tool execution.

The prototype combines signed authentication,
role-based authorization, input and output
guardrails, human approval, replay protection
and audit logging to reduce security risks.
