# IT Onboarding Portal — Login Credentials

This document contains all login credentials generated and configured for testing the role-based workflows of the IT Onboarding Portal.

## App Access URLs
*   **Web Portal:** [http://localhost:5173/](http://localhost:5173/)
*   **Django Admin:** [http://localhost:8000/admin/](http://localhost:8000/admin/)
*   **MailHog Web UI:** [http://localhost:8025/](http://localhost:8025/)

---

## Test Accounts & Credentials

Here are the accounts created during verification:

| User / Role | Email | Password | Role Code | Department | HOD |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **IT Admin** | `admin@portal.local` | `admin123` | `IT_ADMIN` | IT | — |
| **Head of Department (HOD)** | `hod@portal.local` | `!vtL$eUni#J2` | `HOD` | Engineering | — |
| **IT Help Desk** | `ithelp@portal.local` | `#mowEOu9uTBL` | `IT_HELP` | IT | — |
| **End User (Employee)** | `user@portal.local` | `rTGC#!dYtshg` | `END_USER` | Engineering | Jane HOD |

---

## Workflow Testing Guide

You can simulate the complete onboarding request lifecycle by logging in with the accounts above in the following sequence:

1.  **Submit Request (End User)**
    *   Log in as `user@portal.local` with password `rTGC#!dYtshg`.
    *   Select software items from the catalog and submit the request.
2.  **Approve Request (HOD)**
    *   Log in as `hod@portal.local` with password `!vtL$eUni#J2`.
    *   Go to **Approvals**, locate the request, and click **Approve**.
3.  **Complete Installation (IT Help)**
    *   Log in as `ithelp@portal.local` with password `#mowEOu9uTBL`.
    *   Go to **Tasks/Installations**, click **Installed** for each software item, and mark the request **Completed**.
4.  **View Analytics & Logs (IT Admin)**
    *   Log in as `admin@portal.local` with password `admin123`.
    *   Verify dashboard metrics, software distribution charts, and filterable audit logs.

All notification emails can be viewed in real-time in the [MailHog Inbox](http://localhost:8025/).
