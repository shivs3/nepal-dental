# SEO guide

For whoever looks after search traffic.

## What the site does by itself

- Clean addresses, one canonical address per page, breadcrumbs
- `/sitemap.xml` with every page worth indexing, and `/robots.txt`
- Structured data: Organization, WebSite, BreadcrumbList, ItemList, Dentist, FAQPage, Article and Person, only from facts shown on the page. A rating is added only when approved reviews exist.
- Redirects when an address changes, and for the older ones:

| Old | New |
|---|---|
| `/best-dental-clinic-kathmandu` | `/dental-clinics/kathmandu` |
| `/braces-cost-nepal` | `/treatments/braces` |
| `/cheap-root-canal-nepal` | `/treatments/root-canal-treatment` |
| `/emergency-dentist-lalitpur` | `/emergency` |
| `/search`, `/services` | `/clinics`, `/treatments` |

**Thin pages stay out of Google.** A place needs at least 3 published clinics, and a treatment-in-a-place page at least 3 clinics offering it there. Filtered searches are never indexed. Pages join the sitemap by themselves as data grows. On the development copy with 375 published clinics, that gave 57 places and 33 treatment-and-place pages. To grow, add confirmed treatments to clinics, not more pages.

## Keywords and pages

**These have no search volumes.** They come from looking at search results in December 2026 with a tool that searches from the United States. Before spending money or much writing time, check volumes in Google Keyword Planner, set to Nepal, and in Search Console once it has data.

One page per subject; do not write a second page for the same words.

### English

| People look for | Page |
|---|---|
| dentist in Nepal, dental clinic near me | `/`, `/clinics` |
| best dental clinic in Kathmandu, dentist Kathmandu | `/dental-clinics/kathmandu` |
| dental clinic Lalitpur, Bhaktapur, Pokhara, Chitwan | `/dental-clinics/lalitpur`, `…/bhaktapur`, `…/pokhara`, `…/bharatpur` |
| dentist in New Baneshwor, Pulchowk, Chabahil | `/dental-clinics/new-baneshwor-kathmandu` and others |
| dental treatment cost in Nepal | `/dental-cost-guide` |
| braces price in Nepal, clear aligners | `/treatments/braces`; types: `/blog/types-of-braces` |
| root canal cost, RCT price | `/treatments/root-canal-treatment`; explanation: `/blog/what-is-root-canal-treatment` |
| dental implant cost in Nepal | `/treatments/dental-implants`; article: `/blog/dental-implant-cost-nepal` |
| teeth cleaning price, scaling | `/treatments/teeth-cleaning` |
| teeth whitening cost | `/treatments/teeth-whitening`; safety: `/blog/is-teeth-whitening-safe` |
| tooth or wisdom tooth removal | `/treatments/tooth-extraction`, `/treatments/wisdom-tooth-removal` |
| root canal in Kathmandu | `/treatments/root-canal-treatment/kathmandu` |
| toothache relief, bleeding gums | `/blog/toothache-causes-and-relief`, `/blog/what-causes-bleeding-gums` |
| emergency dentist Kathmandu | `/emergency` |
| children's dentist | `/treatments/childrens-dentistry` |

### Nepali

Treatment pages show the Nepali name and the site's own search understands it, but the text is in English. The last column is what to write first.

| People look for | Nearest page now | Nepali page |
|---|---|---|
| दाँत दुख्दा के गर्ने (what to do for toothache) | `/blog/toothache-causes-and-relief` | Write first: results were mostly Hindi sites |
| दाँतमा तार लगाउने मूल्य (price of braces) | `/treatments/braces` | Second: results were news articles |
| दाँत सफा गर्ने खर्च (cost of cleaning) | `/treatments/teeth-cleaning` | Third |
| गिजाबाट रगत आउनु (bleeding gums) | `/blog/what-causes-bleeding-gums` | Later |
| रुट क्यानल उपचार (root canal treatment) | `/treatments/root-canal-treatment` | Later |
| दाँत निकाल्ने (tooth removal) | `/treatments/tooth-extraction` | Later |

A Nepali speaker with dental knowledge should write these. Do not publish machine translations of health advice.

### Who ranks now

International directories such as whatclinic.com hold most price and city searches, with one page per treatment and place. nepalyp.com has a long list of dentists, and pricenepal.com a cost article. They are weak on local detail: confirmed prices with dates, opening hours, areas of a city, and Nepali. That is where this site can be better. **Do not take prices or texts from them.**

## Set up Google's tools

**Search Console**: add `nepaldental.com`, choose the HTML tag, copy only the code inside `content="…"` into Site configuration → Google site verification, confirm, then submit `https://nepaldental.com/sitemap.xml`.

**Analytics**: enter the GA4 ID **or** the Tag Manager ID in Site configuration, not both. If both are present, Tag Manager is used. Nothing loads until the visitor allows it.

- **GA4 alone**: in the data stream's enhanced measurement, turn off "Page changes based on browser history events" and "Site search". The site sends its own page views without the query.
- **Tag Manager**: start the page view tag from the event `page_view_clean`, and use its `page_location`. Do not use the built-in page address or anything that reads the query, which can hold a typed search or a position.

| Event | When |
|---|---|
| `clinic_search`, `clinic_profile_view` | Search, opening a clinic |
| `whatsapp_click`, `phone_click`, `email_click`, `directions_click`, `website_click`, `booking_link_click` | Contact |
| `appointment_request_submitted` | Request saved |
| `clinic_submission_sent` | Clinic form sent |

Mark `appointment_request_submitted`, `whatsapp_click` and `phone_click` as key events. They carry the clinic, treatment or place only. **Never add names, phone numbers, messages or typed searches.** They would be patient data.

**Google Business Profile**: a directory cannot have a profile for the clinics it lists. NepalDental may have one only if it meets Google's rules, for example an office that receives customers.

## Every month

1. Search Console → Pages: look for errors and pages left out.
2. Search Console → Performance: find pages between places 5 and 20 with many views and few clicks. Improve their titles.
3. Compare searches with the table above, and add what is missing.
4. Ask clinics that claimed a page to link to it.
5. Do not buy links or reviews.
