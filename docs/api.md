# API Endpoint Reference

All endpoints are mounted under the `/api` prefix. Requests must supply a valid JSON Web Token (JWT) in the header for protected resources.

```text
Authorization: Bearer <your_jwt_token>
```

---

## 🔒 Authentication `/api/auth`

### 1. Register User
*   **Method:** `POST`
*   **Path:** `/api/auth/register`
*   **Payload:**
    ```json
    {
      "email": "name@company.com",
      "password": "strongpassword123",
      "full_name": "John Doe"
    }
    ```
*   **Returns:** `UserOut` configuration and automatically seeds a default organization.

### 2. Login User
*   **Method:** `POST`
*   **Path:** `/api/auth/login`
*   **Content-Type:** `application/x-www-form-urlencoded`
*   **Payload:** `username=name%40company.com&password=strongpassword123`
*   **Returns:**
    ```json
    {
      "access_token": "<jwt_string>",
      "token_type": "bearer",
      "organization_id": "<uuid>"
    }
    ```

---

## 🌐 Websites & Projects `/api/websites`

### 1. Create Project
*   **Method:** `POST`
*   **Path:** `/api/websites/projects?name=<project_name>`
*   **Returns:** Created `ProjectOut` schema.

### 2. List Projects
*   **Method:** `GET`
*   **Path:** `/api/websites/projects`

### 3. Create Website
*   **Method:** `POST`
*   **Path:** `/api/websites/`
*   **Payload:**
    ```json
    {
      "project_id": "<project_uuid>",
      "name": "Corporate Blog",
      "root_url": "https://blog.company.com"
    }
    ```

---

## 📊 Scans & Audits `/api/scans`

### 1. Trigger Audit Scan
*   **Method:** `POST`
*   **Path:** `/api/scans/websites/{website_id}`
*   **Payload (Optional):**
    ```json
    {
      "website_id": "<website_uuid>",
      "max_pages": 100,
      "max_depth": 3,
      "include_competitors": false
    }
    ```

### 2. List Scan History
*   **Method:** `GET`
*   **Path:** `/api/scans/websites/{website_id}`

### 3. Fetch Crawled Pages Nodes (Crawl Graph)
*   **Method:** `GET`
*   **Path:/api/scans/{scan_id}/pages`
*   **Returns:** Node array containing linking graphs and status codes.

---

## 🔔 Notifications `/api/notifications`

### 1. Create Rule
*   **Method:** `POST`
*   **Path:** `/api/notifications/rules`
*   **Payload:**
    ```json
    {
      "website_id": "<website_uuid>",
      "enabled": true,
      "schedule_cron": "0 12 * * *",
      "score_drop_threshold": 10.0,
      "critical_issue_alert": true,
      "email_to": ["alert@company.com"]
    }
    ```

### 2. Update Rule
*   **Method:** `PUT`
*   **Path:** `/api/notifications/rules/{rule_id}`
