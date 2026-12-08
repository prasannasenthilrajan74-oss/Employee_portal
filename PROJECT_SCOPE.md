# Project Scope Document: IT Onboarding Portal

## 1. Executive Summary
The **IT Onboarding Portal** is a premium, full-stack, role-based application designed to manage and automate the software provisioning request lifecycle for onboarding employees. The application addresses the typical administrative delays and security concerns of employee onboarding by providing department-level approvals, centralized IT ticket assignment, real-time analytics, and a comprehensive, tamper-proof audit log of all configuration modifications.

---

## 2. Key Objectives
* **Automation of Provisioning Workflow:** Transition from manual requests or email threads to a single structured portal with automated state tracking.
* **Role-Based Workflows:** Enforce strict access control separating requests, management, approvals, and installations.
* **Department-Level Compliance:** Ensure Heads of Departments (HODs) approve the specific software list requested by their subordinates before IT tasks are generated.
* **Auditability:** Record all state-changing API operations (POST, PUT, PATCH, DELETE) to meet corporate compliance standards.
* **Operational Dashboard:** Provide administrators with real-time insight into onboarding queues, user counts, and software license distributions.

---

## 3. Scope of User Roles & Permissions
The system enforces four distinct user roles, configured via custom Django Rest Framework (DRF) permission policies:

### 3.1. End User (Employee)
* **Onboarding Request Submission:** Can request one or more software items from the active software catalog.
* **Request Status Tracking:** View status updates (`PENDING_HOD_APPROVAL`, `PENDING_INSTALL`, `COMPLETED`, or `REJECTED`) for their requests.
* **Software Status Summary:** View active installed software (tracked in `SoftwareUsage`) and currently pending requests.
* **Password Management:** Verify account setup, receive OTP codes, and reset/change initial credentials.

### 3.2. Head of Department (HOD)
* **Approval Dashboard:** View pending onboarding requests from employees belonging to their department.
* **Approve / Partial Reject Workflow:** Approve the request while choosing to reject specific software items if they are deemed unnecessary, or reject the entire request.
* **Catalog Management:** Create, view, update, and soft-delete software packages within the master catalog (shared permission with IT Admin).
* **Workflow History:** Access a historical log of all decisions (approvals/rejections) made for their department.

### 3.3. IT Help Desk
* **Installation Queue:** View all approved onboarding requests that are in the `PENDING_INSTALL` state.
* **Item-by-Item Installation:** Mark individual software requests as `INSTALLED` or `REJECTED` (e.g., license unavailable/installation failed).
* **Finalize Request:** Complete the request state to `COMPLETED` once all items are processed, automatically updating user software assignments.

### 3.4. IT Admin (Superuser)
* **Dashboard Analytics:** View high-level metrics (active users, total requests, status breakdowns) and interactive visualization charts.
* **User Management:** Create, view, activate, and deactivate (soft-delete) user accounts, with automated background onboarding emails.
* **Software Catalog Administration:** Manage the catalog of available software, categories, and license types.
* **Audit Trail Investigation:** Browse a paginated list of system logs, filter logs by user/action/date range, and export reports to CSV.

---

## 4. Technical Architecture
The portal utilizes a decoupled, modern architecture optimized for performance, scalability, and dark-mode glassmorphic visual aesthetics:

```mermaid
graph TD
    A[Vite + React 18 Frontend] -->|JWT API Requests| B[Django 4.2 REST API]
    B -->|Read/Write| C[(PostgreSQL Database)]
    B -->|Trigger Async Tasks| D[Redis Message Broker]
    D -->|Task Execution| E[Celery Worker]
    E -->|Send Emails| F[MailHog SMTP Server]
    E -->|Write User Usage| C
```

### 4.1. Frontend Stack
* **Framework:** React 18 (Vite build system).
* **Styling:** TailwindCSS with a custom dark-mode glassmorphic theme.
* **State Management:** Zustand (for JWT-based authentication states and user profiles).
* **Routing:** React Router.
* **Data Visualization:** Recharts (displaying bar charts for software usage and pie charts for request status distributions).

### 4.2. Backend Stack
* **Framework:** Django 4.2 with Django REST Framework (DRF) for API endpoints.
* **Authentication:** Custom JWT authentication (tokens carry employee information and role metadata).
* **Task Queue:** Celery for offloading SMTP email delivery and status updates from the request-response cycle.
* **Broker & Cache:** Redis (running on port `6379`).
* **Database:** PostgreSQL for relational schemas, integrity constraints, and database indexing.
* **Local SMTP Client:** MailHog (port `1025` for SMTP; port `8025` for web interface testing).

---

## 5. Database Schema & Data Models
The PostgreSQL database consists of 8 primary tables:

1. **`users`**
   * Fields: `id`, `emp_id` (unique), `email` (unique), `name`, `role` (`IT_ADMIN`, `HOD`, `IT_HELP`, `END_USER`), `department`, `plant` (`HO`, `P1`–`P5`), `hod_id` (foreign key to self), `is_active` (soft-delete), `is_staff`, `created_at`, `updated_at`.
2. **`otp_tokens`**
   * Fields: `id`, `email`, `otp` (6-digit), `created_at`, `is_used`. Valid for 10 minutes.
3. **`software_catalog`**
   * Fields: `id`, `name` (unique), `category`, `vendor`, `license_type` (`FREEWARE`, `OPEN_SOURCE`, `COMMERCIAL`, `ENTERPRISE`), `is_active` (soft-delete), `created_at`.
4. **`onboarding_requests`**
   * Fields: `id`, `user_id` (foreign key to `users`), `status` (`CREATED`, `PENDING_HOD_APPROVAL`, `APPROVED`, `PENDING_INSTALL`, `COMPLETED`, `REJECTED`), `created_at`, `hod_approval_date`, `completed_date`.
5. **`software_requests`**
   * Fields: `id`, `request_id` (foreign key to `onboarding_requests`), `software_id` (foreign key to `software_catalog`), `software_name` (denormalized for audit), `category`, `license_type`, `status` (`PENDING`, `INSTALLED`, `REJECTED`), `created_at`.
6. **`approvals`**
   * Fields: `id`, `request_id` (foreign key to `onboarding_requests`), `approver_id` (foreign key to `users`), `role`, `action` (`APPROVED`, `REJECTED`, `COMPLETED`), `notes` (text), `created_at`.
7. **`software_usage`**
   * Fields: `id`, `software_id` (foreign key to `software_catalog`), `user_id` (foreign key to `users`), `assigned_date`, `unassigned_date` (null indicates active usage).
8. **`audit_logs`**
   * Fields: `id`, `user_id` (foreign key to `users`, null if system/anonymous), `action` (e.g. `CREATE_USER`, `APPROVE_REQUEST`), `resource_type`, `resource_id`, `old_value` (JSON), `new_value` (JSON), `timestamp`, `ip_address`.

---

## 6. Business Workflows & Asynchronous Notification Triggers
The lifecycle of an employee onboarding request follows a strict workflow, notifying actors asynchronously via Celery tasks:

```mermaid
sequenceDiagram
    autonumber
    actor EU as End User (Employee)
    actor HOD as Head of Dept
    actor IT as IT Help Desk
    participant C as Celery & Redis
    participant MH as MailHog

    Note over EU: Account created by IT Admin
    C->>MH: send_welcome_email (credentials + temp password)
    EU->>EU: Submits Onboarding Request
    activate EU
    EU->>C: Trigger send_hod_approval_request
    deactivate EU
    C->>MH: Notification to HOD
    HOD->>HOD: Reviews Request (Approves / Rejects items)
    activate HOD
    HOD->>C: Trigger send_ithelp_task_list
    deactivate HOD
    C->>MH: Notification to IT Help Team
    IT->>IT: Installs Software & Marks Items Done
    activate IT
    IT->>C: Trigger send_completion_email
    deactivate IT
    C->>MH: Welcome/Access Readiness Notification
```

### Detailed Event Triggers:
1. **User Account Provisioning:** IT Admin creates a user profile -> triggers `send_welcome_email` containing the generated credentials and temporary password.
2. **Request Submission:** End User submits software selection form -> request transitions to `PENDING_HOD_APPROVAL` -> triggers `send_hod_approval_request` to the user's mapped HOD.
3. **Department Review:** HOD logs in and approves/rejects the request -> request transitions to `PENDING_INSTALL` -> triggers `send_ithelp_task_list` to the IT Help Desk mail distribution.
4. **IT Provisioning & Completion:** IT Help installs software and completes task -> request transitions to `COMPLETED` -> triggers `send_completion_email` to the End User with a summary of successfully installed applications.
5. **Security Verification (OTP):** Any user requests password changes -> triggers `send_otp_email` with a 6-digit verification code.

---

## 7. Out of Scope
* **Automated Package Deployment:** The portal does not perform physical silent installation of software on client workstations (e.g., via SCCM/Intune/Ansible); installations are performed manually or via external scripts by the IT Help team and recorded in the portal.
* **Active Directory / LDAP Sync:** Users are managed directly within the Django PostgreSQL database, not synced with external directory services (though the schema supports future transition to LDAP/SAML).
* **Hardware Inventory Management:** The portal focuses strictly on software provisioning and licensing and does not track physical assets like laptops, monitors, or keyboards.
