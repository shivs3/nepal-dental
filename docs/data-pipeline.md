# Clinic data guide

For the people who research and check clinics. It covers how a clinic gets from "found somewhere" to "on the site".

## The rules

1. **Never invent anything.** An empty field is fine. A guess is not.
2. **Write down the source** of every clinic and every price.
3. **Found online is not verified.** Verified means you confirmed it with the clinic.
4. **Do not copy** descriptions, photos or reviews from other sites. Ask the clinic for its own.
5. **Do not collect from Google Maps**, or from sites that refuse robots, need a login or show a CAPTCHA. Opening a page yourself to check a phone number is fine.
6. **Never record patient information.**

## The steps

| Step | What happens | Who |
|---|---|---|
| Discover, collect | OpenStreetMap, Overture Maps, clinics' own websites, forms from clinics, phone calls | Researcher |
| Normalise | Phone numbers become +977…, the place is matched, links are cleaned | Automatic |
| Find duplicates | Similar name, phone, website or position | Automatic, then a person |
| Validate | Bad numbers, links and positions outside Nepal are refused | Automatic |
| Verify | Call or visit | Researcher |
| Approve, publish | "Approve and publish" | Clinic Manager or Admin |

## Import a file

Admin → Clinics → **Import from file**. CSV (saved as UTF-8) or Excel, up to 5 MB and 5,000 rows.

1. Export first: it gives you a file with the right columns.
2. For a new clinic leave `slug` empty. To change one, keep its `slug`.
3. An empty cell changes nothing, so you cannot erase a value this way.
4. Leave "Only check the file, save nothing" on, and read the result.
5. Turn it off and import again. If one row is wrong, nothing is saved.

New clinics wait for review. The columns `verification_status`, `publication_status` and `last_verified_at` are ignored on import.

| Column | Example |
|---|---|
| `name` | The clinic's own name (required) |
| `phone`, `phone_alt`, `whatsapp` | `9800000000` or `01-4000000` |
| `latitude`, `longitude` | `27.7172`, `85.3240` |
| `treatments` | `braces;dental-filling` (the last part of a treatment's address, separated by `;`) |
| `hours_sun` … `hours_sat` | `09:00-18:00` or `closed` |
| `source_url` | Page where you found it |

Prices work the same way under Prices. `clinic` and `treatment` are the last part of their addresses; `verified_on` is the day you checked, as `2026-12-29`.

## Duplicates

Admin → **Possible duplicates**. Open a pair, compare, and choose which listing to keep, or "These are different clinics". A merge moves everything to the one you keep and redirects the other's address. **It cannot be undone**, so call the clinic if unsure: branches often share a name and phone.

## Verify a clinic

Call the number on the listing, not one somebody sent you. Confirm:

- [ ] Name, address and that it is open
- [ ] Phone and WhatsApp
- [ ] Opening hours for each day, Saturday included
- [ ] Treatments it offers
- [ ] Prices it agrees to publish, and what they include
- [ ] Names of dentists, and their Nepal Medical Council numbers

Then open the clinic, set the status and save.

| Status | Use when |
|---|---|
| Unverified | Nobody has checked |
| Partially verified | Some of it is confirmed, such as the phone |
| Verified | All shown details are confirmed with the clinic |
| Needs update | Something seems out of date |
| Inactive | Closed. This hides the listing. |

Check again every six months; sort search by "Recently verified" to see the freshest.

## Prices

- Enter what the source says: fixed, range, starting from, or up to.
- Put conditions beside it, such as "per tooth" or "without crown".
- Tick "confirmed" only when the clinic told you itself.
- After looking at the source again, select the prices and choose "I checked these at their source today".
- No price is better than an old one: the site then shows "Contact clinic for pricing."

## OpenStreetMap

`python manage.py import_osm` loads the extract kept in the project. It can be run again without making copies, and accepts a newer file in the same format: `import_osm path/to/file.json`. The data is under the ODbL licence, so "© OpenStreetMap contributors" must stay visible on the site.

## Overture Maps

`python manage.py import_overture` loads 752 dental clinics from the Overture Maps places release of 2026-12-16. Most entries come from businesses' public Facebook pages, shared by Meta under the open CDLA-Permissive-2.0 licence. Before they were saved in the project we removed schools, suppliers, labs, dentists' personal pages, places Overture rates below 0.5 for existing, and repeats. Emails were left out because many are personal.

- A clinic we already have (nearly the same name, and close by) gets its missing details filled in. No second listing is made.
- **Map pins can be a few streets out.** Where several clinics share one pin, usually the centre of a town, we kept the district and dropped the pin.
- New places wait for review.

## Publish what passed the checks

`python manage.py publish_checked` publishes collected clinics that passed every automatic check. Add `--dry-run` to only count. They stay **Unverified**. These still wait for a person:

- a name that is generic or does not sound dental, or a place Overture rates below 0.6
- the newer of two listings that may be the same clinic
- anything a clinic sent in itself
