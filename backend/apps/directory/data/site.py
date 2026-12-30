"""Static pages, homepage order, general questions and redirects for old links."""

SECTIONS = ['hero', 'banner', 'treatments', 'nearby', 'featured', 'locations', 'costs', 'how', 'dentists',
            'articles', 'testimonials', 'clinics_cta', 'faqs']
HIDDEN = {'testimonials'}

REDIRECTS = {
    '/search': '/clinics',
    '/best-dental-clinic-kathmandu': '/dental-clinics/kathmandu',
    '/cheap-root-canal-nepal': '/treatments/root-canal-treatment',
    '/braces-cost-nepal': '/treatments/braces',
    '/emergency-dentist-lalitpur': '/emergency',
    '/services': '/treatments',
}

FAQS = [
    ('Is a request the same as a confirmed appointment?', 'No. It tells the clinic when you would like to come. Your appointment is confirmed only when the clinic replies and agrees a time.'),
    ('Does NepalDental charge patients?', 'No. Searching and sending a request are free. You pay the clinic for your treatment.'),
    ('What does "Verified" mean?', 'We checked the clinic\'s details, and the date of the last check is shown on its page. It is not a judgement on the quality of its treatment. Listings marked "Unverified" come from public sources and have not been checked by us yet.'),
    ('Where do the prices come from?', 'From the clinics: either from their own website, with a link and the date we checked, or given to us directly. If we have no price, we say so. The final cost depends on your examination.'),
    ('How is the "Recommended" order decided?', 'By whether we have verified the clinic, how complete its details are, and patient reviews. Clinics cannot pay to change it.'),
    ('How do I correct or remove a listing?', 'Clinics can claim, correct or remove a listing from the [For clinics](/for-clinics) page. We check every request before changing anything.'),
]

PAGES = {
    'about': ('About NepalDental', '''NepalDental helps people in Nepal find a dental clinic, understand treatments and ask for an appointment.

## What we do

- **List clinics** with their location, contact details, hours and treatments.
- **Show prices** that clinics publish or give us, with the source and the date.
- **Explain treatments** in plain language, with references.
- **Pass on your request** to the clinic you choose. The clinic confirms the appointment, not us.

We are not a dental clinic, and we do not give dental treatment or personal medical advice.

## How we collect information

Listings start from public sources, mainly OpenStreetMap, Overture Maps and clinics' own websites. Clinics can also register or correct their details. New listings are marked **Unverified** until we have checked them.

## How we keep it honest

- We never sell a place in the "Recommended" order.
- We publish only reviews written by patients, and we never invent ratings.
- If we do not know a price, we say so.
- Health articles list their sources and say whether a dentist has reviewed them.

Found a mistake? [Tell us](/contact).

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database Licence. Some listings use data from the [Overture Maps Foundation](https://overturemaps.org), under the [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/) licence.'''),
    'contact': ('Contact us', '''## Patients

To book or change an appointment, please contact the clinic directly. We cannot see a clinic's diary.

## Clinics

You can [register a clinic](/for-clinics/register), claim a listing, or ask us to correct or remove one.

## In an emergency

Do not wait for a reply from us. If you have trouble breathing or swallowing, go to the nearest hospital emergency department or call an ambulance on 102. See also [what to do in a dental emergency](/blog/dental-emergency-what-to-do).'''),
    'privacy': ('Privacy policy', '''This page explains what information NepalDental collects and why.

## When you send an appointment request

We store your name, phone number, the clinic, and anything else you choose to add: email, treatment, preferred date and time, and a message. We use it to help you reach the clinic and to handle problems.

- If you continue on **WhatsApp or email**, you send the message yourself from your own app. It then goes to the clinic, and WhatsApp or your email provider handles it under its own policy.
- If the clinic **receives requests through NepalDental**, it can see your request in its account.
- Please do not include medical details that the clinic does not need yet.

## When you create an account

We store your name, contact details and a protected form of your password.

## Your location

We ask for your location only when you choose "Use my location". Your browser asks for your permission first. We use it to sort clinics by distance and do not save it to a profile. You can type a place instead.

## Search history

Recent searches are kept in your own browser, not on our servers. You can clear them or switch them off in the search box.

## Analytics

If analytics is switched on, we measure things such as page views, searches by treatment or city, and clicks on contact buttons. We do not send names, phone numbers, email addresses, messages or exact locations to analytics services.

## Maps

Maps load images from a map provider, which receives your IP address, as with any website you visit. Maps load only on pages that show one.

## Sharing

We do not sell personal information. We share it with the clinic you choose, with companies that host our service, and where the law requires it.

## Your choices

You can ask for a copy of your information, or ask us to correct or delete it. [Contact us](/contact).'''),
    'terms': ('Terms and conditions', '''By using NepalDental you agree to these terms.

## What this service is

NepalDental is an information and directory service. We do not provide dental treatment, and we are not a party to any agreement between you and a clinic.

## Appointment requests

A request is **not a confirmed appointment**. The clinic must confirm it. Clinics may decline or suggest another time.

## Information about clinics

We take care to be accurate, but details can change. Listings marked "Unverified" have not been checked by us. Confirm important details with the clinic.

## Prices

Prices are for information. They are not quotes or offers. The clinic decides the final price after examining you.

## Reviews

Reviews must be honest and about your own experience. We may remove reviews that are false, abusive or reveal someone's private information.

## Clinics

If you submit details for a clinic, you confirm that you are allowed to do so and that the details and images are correct and yours to use. We may check, edit, refuse or remove any listing.

## Health information

Our articles are for general education. See the [medical disclaimer](/disclaimer).'''),
    'disclaimer': ('Medical disclaimer', '''The health information on NepalDental is for general education. It is not a diagnosis, and it does not replace advice from a dentist or doctor who has examined you.

- Do not delay getting care because of something you read here.
- Do not start, stop or change a medicine because of an article.
- Treatments have risks and do not suit everyone. Discuss your own case with a dentist.

Each article lists its sources and shows whether a dentist has reviewed it. "Not yet medically reviewed" means that no dentist has checked it for us.

**Emergency:** if you have trouble breathing, swallowing or speaking, or swelling that is spreading in your face or neck, go to a hospital emergency department or call an ambulance on 102.'''),
}
