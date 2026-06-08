# Google OAuth Setup Guide

## Quick Setup Instructions

### 1. Create Google OAuth App

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable these APIs:
   - Google+ API
   - Google OAuth2 API

### 2. Create OAuth Credentials

1. Go to "Credentials" in the left sidebar
2. Click "Create Credentials" -> "OAuth 2.0 Client ID"
3. Select "Web application"
4. Add authorized redirect URI: `http://127.0.0.1:5000/auth/google/callback`
5. Click "Create"
6. Copy the Client ID and Client Secret

### 3. Configure Environment Variables

#### Option A: Using PowerShell (Windows)
```powershell
$env:GOOGLE_CLIENT_ID="your-client-id"
$env:GOOGLE_CLIENT_SECRET="your-client-secret"
```

#### Option B: Using Command Prompt (Windows)
```cmd
set GOOGLE_CLIENT_ID=your-client-id
set GOOGLE_CLIENT_SECRET=your-client-secret
```

#### Option C: Using .env file
1. Copy `.env.example` to `.env`
2. Edit `.env` and add your credentials:
```
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
```

### 4. Restart Flask Application

Stop the current Flask app and restart it:
```bash
python app.py
```

### 5. Test Google Login

1. Go to `http://127.0.0.1:5000/login`
2. Click "Continue with Google"
3. Sign in with your Google account
4. You should be redirected back to the dashboard

## Troubleshooting

### Error: "invalid_client"
- Make sure Client ID and Secret are correct
- Check that redirect URI matches exactly: `http://127.0.0.1:5000/auth/google/callback`
- Ensure environment variables are set correctly

### Error: "redirect_uri_mismatch"
- Verify the redirect URI in Google Console matches exactly
- Check for trailing slashes or http vs https

### Error: "access_denied"
- User denied permission - try again and accept the permissions

## Security Notes

- Never commit your Client Secret to version control
- Use different credentials for development and production
- Consider using environment variables for production deployments
