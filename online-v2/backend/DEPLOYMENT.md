# Hunter AI cloud deployment

The release workflow `.github/workflows/hunter-cloud-release.yml` deploys the Node gateway to Google Cloud Run and builds an Android APK configured for that gateway. It deliberately stops before deployment when required owner-controlled configuration is missing. CI-only APKs are not release builds.

## One-time Google Cloud setup

1. Create or select a Google Cloud project and enable Cloud Run, Artifact Registry, IAM Credentials, and Secret Manager APIs.
2. Create an Artifact Registry Docker repository in the chosen region.
3. Create a dedicated Cloud Run runtime service account. Grant it permission to verify Firebase ID tokens for the Firebase project and Secret Manager Secret Accessor on the three provider secrets below.
4. Create these Secret Manager secrets and add the actual credentials as secret versions:
   - `HUNTER_GEMINI_API_KEY`
   - `HUNTER_GROQ_API_KEY`
   - `HUNTER_MODERATION_API_KEY` (must be an API that implements the OpenAI moderation endpoint and response schema; the current backend uses `/moderations` and fails closed if this is unavailable)
5. Configure GitHub Actions Workload Identity Federation for this repository. Grant its deploy service account permission to push to the Artifact Registry repository, deploy/update Cloud Run services, and act as the Cloud Run runtime service account.

## GitHub Actions configuration

Add these repository **Variables**:

- `GCP_PROJECT_ID`
- `GCP_REGION`
- `GCP_ARTIFACT_REPOSITORY`
- `GCP_RUNTIME_SERVICE_ACCOUNT` (full service-account email)
- `HUNTER_FIREBASE_PROJECT_ID`
- `HUNTER_FIREBASE_API_KEY`
- `HUNTER_FIREBASE_APP_ID`
- `HUNTER_FIREBASE_SENDER_ID`
- `HUNTER_GEMINI_MODEL` (model ID enabled for the project)
- `HUNTER_GROQ_MODEL` (model ID enabled for the account)

Add these repository **Secrets**:

- `GCP_WORKLOAD_IDENTITY_PROVIDER` (full provider resource name)
- `GCP_DEPLOY_SERVICE_ACCOUNT` (deployer service-account email)

Then in Firebase Authentication, enable the **Anonymous** sign-in provider for `HUNTER_FIREBASE_PROJECT_ID`. Register the Android app whose package ID is `com.aistudio.hunterindris.xrtz.offline`; use its matching Firebase app ID and API key above. Restrict the Firebase API key to the Android app/package and required Firebase APIs. Do not put Gemini, Groq, or moderation credentials in GitHub Variables or the APK.

Finally run **Actions → Hunter Cloud AI Release → Run workflow**. The workflow deploys the backend, checks its HTTPS health endpoint, builds the configured APK, and uploads `Hunter-System-Configured-APK`. If a required setting is absent or a deployment permission is missing, it stops and reports the missing setting. Do not distribute the CI-only APK.

## Important release limitations

- Gemini is primary; Groq is used for transient failures. Provider model IDs, quotas, billing/free-tier availability, and terms must be checked in the provider consoles.
- Moderation currently requires a separately configured OpenAI-compatible moderation endpoint and key. The backend intentionally fails closed if moderation fails.
- Current quota counters are in-memory per instance and reset on restart. The configured Cloud Run max instance count limits scale, but a durable shared limiter and operational monitoring are still required before a public launch.
- The Android APK produced by this workflow is a configured debug APK, suitable for controlled installation/testing, not a Play Store-signed production release.
- A successful CI build does not replace testing on a physical Android device, including a 2 GB RAM device.
