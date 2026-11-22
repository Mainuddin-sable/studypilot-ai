# Application screenshots

This public gallery contains only genuine captures of the running StudyPilot application. Do not use mockups or edited composites as application screenshots.

## Capture status

| Screen | Public capture status |
|---|---|
| Login | Included below. |
| Register | Not captured. |
| Dashboard | Not captured. |
| PDF library | A local owner-provided capture exists, but it is excluded because it shows personal account and document details. |
| AI assistant with a cited answer | Not captured. The local assistant capture shows only the empty state and is excluded because it contains personal account details. |
| Generated quiz | Not captured. The local quiz setup capture is excluded because it contains personal account details. |
| Quiz results | Not captured. |

The excluded JPEGs remain in the local working directory and are ignored by Git. They have not been edited or deleted. The login screenshot below was visually reviewed and contains no personal account information.

## Login

![StudyPilot login screen](login.png)

## Capture the remaining screens

1. Start the backend and frontend using the commands in the root [README](../../README.md#local-setup), then open `http://127.0.0.1:5173`.
2. Select “Create an account” to capture the registration screen. Do not submit a form just to take the screenshot.
3. Sign in with a test account and capture the dashboard.
4. Upload a non-sensitive, text-based PDF you are allowed to use. Capture the PDF library after confirming the visible filename is safe to publish.
5. Ask a question answerable by that PDF. Verify the real answer and page citation, then capture the assistant. This sends document content to the configured Gemini provider and may use its quota.
6. Generate a quiz from real study content and capture the generated questions, then submit answers and capture the actual results.
7. Before adding captures, inspect them for email addresses, account names, document titles, document text, credentials, tokens, and browser developer tools. Redact private details in a separate copy or leave that capture out of the public repository.

Save approved captures in this folder with descriptive names. The `.gitignore` excludes the known private owner screenshots by filename; inspect any new image before staging it.
