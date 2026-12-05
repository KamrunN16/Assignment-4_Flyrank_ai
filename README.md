# Auth API (FlyRank A4)

A FastAPI backend that uses Supabase Auth for signup, login and logout, and protects routes by verifying JWT bearer tokens.

## Setup
1. Copy `.env.example` to `.env`.
2. Fill in your Supabase Project URL and anon key:
   ```
   SUPABASE_URL=your_project_url
   SUPABASE_KEY=your_anon_key
   ```
3. In Supabase, go to Authentication → Sign In / Providers → Email and turn off "Confirm email".

## Run
```bash
pip install -r requirements.txt
uvicorn main:app --port 8000
```
Open http://localhost:8000/docs for Swagger UI.

## API reference
| Method | Endpoint | Auth needed |
|---|---|---|
| POST | /auth/signup | No |
| POST | /auth/login | No |
| POST | /auth/logout | Yes |
| GET | /protected/profile | Yes |
| GET | /protected/dashboard | Yes |
| GET | /public/info | No |

## Swagger UI

Routes with lock icons:

![Swagger routes](docs/swagger-1.png)

Authorizing with a JWT:

![Swagger authorize](docs/swagger-2.png)

Calling the protected profile route (200 OK):

![Swagger profile](docs/swagger-3.png)