# Audit: what was there, and what changed

For the owner and developers. It covers the project folder. The live site, its server and its database were not inspected.

## Before

**Worked and was kept:** the Django and Next.js structure, accounts, clinic and dentist records, bookings with free times, payments code, blog, reviews, the admin theme, the brand (name, logo, green colours) and page addresses.

| Area | Weakness found | Now |
|---|---|---|
| Directory | No places, treatments, price sources or listing history. Clinics needed an account to exist. | Full directory with sources, verification history and duplicate checks |
| Search | Filters and sorting did not combine; text had to match closely | One search for all filters, with English and Nepali names |
| Prices | No source or date | Each price has a type, source, address, conditions and date checked |
| SEO | Public pages were empty until JavaScript ran; no sitemap or structured data | Pages built on the server, with sitemap, canonicals and structured data |
| Home page | Fixed text, testimonials and figures in the code | Managed in the admin; testimonials need a note of consent |
| Emails | Background jobs went to a queue nobody read, so codes and reminders never left | Fixed, with a test |
| Bookings | Two people could take one time; the email said "confirmed" before the clinic had answered | Fixed, with tests. The clinic's own confirmation sends a second email. |
| Private files | Medical and verification files had public addresses | Signed links that expire |
| Clinics' edits | Went live unchecked | Prices, photos and descriptions wait for approval |
| Software | Out of date: 121 known security notices in Python packages | Django 5.2 LTS and updated packages: 1 left, with no fix available when checked |
| Release process | No migration files in the project; every push to `main` deployed | Migration files included; deployment starts by hand |
| Tests | Few | 72 backend tests |

## Decisions

| Decision | Reason |
|---|---|
| Improve, do not rebuild | The structure was sound; the gaps were in data, search and content |
| Appointment *requests* beside bookings | Most clinics have no account, and a request works for all of them |
| Rules, not AI, to understand searches | Fast, free, predictable, and nothing a visitor types leaves the site |
| Listings from OpenStreetMap | Open licence that allows reuse with credit. Google Maps data was not collected, as its terms forbid it. |
| No bot-protected or refusing sites | Sites that blocked robots or showed a check were left out |
| Nobody is marked verified automatically | Finding a clinic online proves nothing about it |

## Removed or changed on purpose

- The "Request Emergency Clinic" form. It stored health details and said clinics were notified. The page now lists clinics to call.
- "Continue with Google", which only said "coming soon". It needs a Google client ID.
- The choice of payment method while booking.
- Unused packages, among them LangChain and ChromaDB.

## Data collected

| | Count |
|---|---|
| Clinics | 430: 427 from OpenStreetMap, 3 from their own websites |
| Published on the development copy, for viewing only | 375 |
| … with a phone number | 100 |
| … with an email address | 18 |
| … with a website | 10 |
| … with a map position | 372 |
| Verified | 0 |
| Prices | 57, from 3 clinics' own websites |
| Possible duplicates to check | 22 |
| Places, treatments, articles | 105, 16, 12 |

The main gap is contact details: most listings still lack a phone number, so visitors cannot reach those clinics from the site. No clinic photos were collected, because rights to them were not clear.

## Still open

1. Call clinics to verify them and collect phone numbers, prices and photos. This matters most.
2. A dentist should review the treatments and articles, and a lawyer the privacy policy and terms.
3. Nepali pages. Searches in Nepali mostly return Hindi sites or news, so there is room (see [seo.md](seo.md)).
4. The items under "Known limits" in [architecture.md](architecture.md).
