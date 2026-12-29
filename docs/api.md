# API

For developers. Base address `https://api.nepaldental.com/api/v1/`. Interactive documentation is at `/api/docs/`; it is incomplete for some older endpoints.

Answers look like `{"success": true, "data": …}`. Paginated lists put `count`, `total_pages` and `results` at the top level. Signed-in requests send `Authorization: Bearer <access token>` from `auth/login/`.

## Directory (no account needed)

| Method | Path | Returns |
|---|---|---|
| GET | `clinics/` | Clinic search, below |
| GET | `clinics/{slug}/` | One clinic |
| GET | `directory/treatments/`, `directory/treatments/{slug}/` | Treatments |
| GET | `directory/costs/` | Published prices |
| GET | `directory/locations/`, `directory/locations/{slug}/` | Places |
| GET | `directory/autocomplete/?q=` | Suggestions |
| GET | `directory/site/`, `directory/pages/{slug}/` | Site settings, pages |
| GET | `directory/sitemap/`, `directory/redirects/` | For the website |
| POST | `directory/appointment-requests/` | Saves a request, returns the prepared messages |
| POST | `directory/submissions/` | New clinic, claim, correction or removal |

For clinic owners: `directory/owner/requests/` and `directory/owner/requests/{uuid}/`.

## Clinic search

| Parameter | Example | Meaning |
|---|---|---|
| `q` | `root canal in lalitpur` | Free text; place, treatment and price limits are recognised |
| `treatment`, `location` (or `city`) | `braces`, `pokhara` | Slugs |
| `lat`, `lng`, `radius_km` | `27.71`, `85.32`, `5` | Around a point |
| `price_min`, `price_max`, `has_prices` | `10000` | Published prices only |
| `verified`, `emergency`, `open_now` | `true` | |
| `min_rating`, `min_reviews` | `4` | Approved reviews only |
| `sort` | `recommended`, `nearest`, `rating`, `lowest_price`, `most_reviewed`, `recently_verified`, `name` | `nearest` needs a position, `lowest_price` a treatment |
| `page`, `page_size` | `2` | |

## Other areas

| Prefix | Contents |
|---|---|
| `auth/` | `register/`, `login/`, `logout/`, `token/refresh/`, `verify-otp/`, `resend-otp/`, `password-reset/`, `password-reset/confirm/`, `change-password/`, `me/` |
| `users/` | Profile, saved clinics, medical history, documents |
| `dentists/`, `reviews/`, `blog/` | Public reading; changes need an account |
| `appointments/` | Bookings, free times, waiting list |
| `payments/` | Khalti, eSewa, Stripe, invoices |
| `ai/` | Chat and symptom check |
| `emergency/`, `notifications/`, `chat/`, `uploads/`, `dashboard/` | |
| `admin-panel/` | Administrators only |
| `search/` | Older search addresses, kept working |

`GET /health/` reports whether the service runs. `files/{token}/` serves private files through signed links that last an hour.

## Limits per hour

| Who | Limit |
|---|---|
| Without an account | 100 (public directory reads 3,000) |
| Signed in | 1,000 |
| Forms | 10 |
| Sign-in and codes | 20 |
| AI questions | 30 |

Over the limit the answer is `429` with a `Retry-After` header.
