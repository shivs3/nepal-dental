# Admin guide

For staff who run NepalDental. For writing pages and articles see [cms-guide.md](cms-guide.md); for researching clinics see [data-pipeline.md](data-pipeline.md).

Sign in at `https://api.nepaldental.com/admin/`. It opens only from addresses the server administrator has allowed.

## Every day

Look at **Waiting for review** in the menu:

1. **Appointment requests**
2. **Clinic submissions**
3. **Possible duplicates**

Then new **Reviews** and **Blog Comments**.

## Appointment requests

A saved request means a patient filled in the form. The patient sends the WhatsApp or email message themselves, so the clinic may not have received it.

1. Open the request and call the clinic if the patient seems to be waiting.
2. Set the status: Clinic contacted, Confirmed by clinic, Declined, Closed or Spam.

Mark one as confirmed only when the clinic has confirmed. The patient gets no message from this change, so tell them. Requests hold personal details: do not copy them elsewhere, and delete old ones you no longer need.

**Appointments** is a different list: bookings made by signed-in patients with clinics that have an account. There, the patient does get an email when the clinic confirms.

## Clinic submissions

| Kind | Check before approving |
|---|---|
| New clinic | It exists, and is not already listed. Call its number. |
| Claim | The person works there. **Call the number on the listing, not the one in the form.** An approved claim lets that account see patients' requests. |
| Update | The new details are right |
| Removal | The request comes from the clinic. The listing is hidden, not deleted. |

"Approve" applies the change at once and publishes a new clinic as "Unverified". "Reject" changes nothing on the site.

## Clinics

Select clinics in the list, then choose an action:

| Action | Effect |
|---|---|
| Approve and publish | Visible on the site |
| Unpublish (back to review) | Hidden, waiting |
| Mark as needing an update | Stays visible, with that status |
| Deactivate / Reactivate | Hides or shows the listing |
| Look for duplicates among these | Adds pairs to Possible duplicates |

Saving a published clinic changes the site straight away. To set the verification status, open the clinic, choose the status and how you checked, add a note and save. The history keeps your name and the date.

What clinics send waits under **Clinic Services** and in the clinic's gallery. "Approve as sent by the clinic, and publish the prices" also marks those prices as confirmed by the clinic. Approve a photo only when the clinic has the right to use it and no patient can be recognised without written consent.

**Verification Docs** are private. Open them only when you need to.

## Dentists

Publish a dentist only with their agreement or from the clinic's own website. Check the Nepal Medical Council number before marking someone verified. Never add qualifications or years of experience you have not seen confirmed.

## Reviews

Approve reviews that describe a real visit. Reject abuse, advertising and anything with private health details about another person. **Do not reject a review because it is negative**, and never write one.

## Staff accounts

1. **Users** → add the person, with a password of their own.
2. Tick "Staff status".
3. Under groups, choose one role.

| Role | Can |
|---|---|
| Admin | Nearly everything, including bookings, users and site configuration |
| Clinic Manager | Clinics, dentists, prices, submissions, requests; may verify and publish |
| Data Researcher | Add and edit clinic data; cannot publish or verify |
| Content Editor | Articles, treatments, places, pages, homepage |
| SEO Manager | Titles and descriptions, redirects, site configuration |

A superuser can do everything; keep that to one or two people. When someone leaves, untick "Active" rather than deleting the account.

## Problems

| Problem | Look at |
|---|---|
| A clinic does not show | It must be published, active, and not "Inactive" |
| A change does not show | Wait a minute and reload; some data is held briefly |
| A treatment is missing from a clinic | The service must be confirmed, approved and active |
| Patients get no emails | Ask the server administrator to check the email settings and the Celery worker |
| Cannot open the admin | Your internet address may have changed; it must be on the allow list |
