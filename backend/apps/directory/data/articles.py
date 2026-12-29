"""Original articles. Each fact comes from the listed references. None has been reviewed by a dentist yet."""
from . import references as ref

CATEGORIES = [
    'General Dental Health', 'Oral Hygiene', 'Dental Treatments', 'Cosmetic Dentistry', 'Pediatric Dentistry',
    'Orthodontics', 'Dental Implants', 'Gum Diseases', 'Tooth Pain', 'Dental Emergencies', 'Dental Care for Children',
    'Dental Care for Adults', 'Dental Care for Senior Citizens', 'Frequently Asked Dental Questions',
]

ARTICLES = [
    dict(
        slug='how-often-should-you-visit-a-dentist', title='How often should you visit a dentist?',
        category='General Dental Health', treatment='dental-checkup',
        excerpt='There is no single answer for everyone. Here is what decides how soon you should go back.',
        content='''Many people see a dentist only when something hurts. The trouble is that early tooth decay usually has no symptoms, so pain often means the problem has already grown.

## The short answer

Ask your dentist when to come back, because the right gap depends on you. As an outer limit, NHS guidance in the UK is to see a dentist if you have not had a check-up for **2 years**, or **1 year** if you are under 18.

## Who may need to go more often

You may be asked to come back sooner if you:

- have had several cavities or gum disease
- smoke or use tobacco in any form
- have diabetes
- wear braces, dentures or have implants
- are pregnant

## Do not wait for the next check-up if

- your gums bleed when you brush
- toothache lasts more than two days
- you have an ulcer, lump or red patch in your mouth
- a tooth is loose or broken

## Going for the first time in years?

That is common. Tell the clinic when you book, bring a list of your medicines, and ask for a written plan with prices so you can decide what to do first. You can [compare clinics near you](/clinics) and see [published check-up prices](/treatments/dental-checkup).''',
        references=[ref.GUM, ref.DECAY, ref.TOOTHACHE], faqs=[],
    ),
    dict(
        slug='what-is-root-canal-treatment', title='What is root canal treatment, and does it hurt?',
        category='Dental Treatments', treatment='root-canal-treatment',
        excerpt='What happens at each step, how it feels, and what to ask about the price.',
        content='''Root canal treatment has a frightening reputation. In practice it is a way to *stop* the pain of an infected tooth and keep the tooth.

## Why a tooth needs it

Inside each tooth is soft tissue called the pulp. Decay, a crack, gum disease or an abscess can let infection reach it. If the infection is not treated, the tooth may have to be removed.

## Step by step

1. **Numbing.** You normally have a local anaesthetic. You are awake but should not feel pain.
2. **Cleaning.** The dentist opens the tooth, removes the infected pulp and cleans the space inside.
3. **Filling.** The space is filled and the tooth is sealed.
4. **Protecting.** A badly damaged tooth may need a crown on top.

It often takes two or more visits, sometimes with a temporary filling in between.

## How you may feel afterwards

Expect numbness for a few hours, then some soreness and swelling that should improve within a couple of weeks. Go back to your dentist if it does not.

## What it costs in Nepal

Prices depend on the tooth and the clinic, and back teeth usually cost more than front teeth. We show only prices that clinics publish or give us, with the date we checked them: see the [root canal price list](/dental-cost-guide?treatment=root-canal-treatment). Ask whether the X-rays and crown are included.''',
        references=[ref.ROOT_CANAL],
        faqs=[('Is it better to remove the tooth?', 'Dentists usually try to save a natural tooth when they can, but it depends on its condition. Ask what each option would mean for you, including the cost of replacing a removed tooth.')],
    ),
    dict(
        slug='dental-implant-cost-nepal', title='How much do dental implants cost in Nepal?',
        category='Dental Implants', treatment='dental-implants',
        excerpt='Why one quote can be far higher than another, and how to compare them fairly.',
        content='''Implant prices are hard to compare because clinics do not all quote for the same thing. This guide explains what to look for.

## An implant has several parts

| Part | What it is |
|---|---|
| Implant body | Placed in the jawbone in place of the root |
| Abutment | Connects the implant body to the visible tooth |
| Crown | The visible tooth |

One clinic may quote for surgery only. Another may include the crown. Before comparing two prices, ask each clinic for the **total cost of a finished tooth**.

## What can add to the total

- Consultation, X-rays and scans
- A bone graft or sinus lift, if there is not enough bone
- The implant brand and the crown material
- Removing the old tooth
- Follow-up visits

## Published prices

Our [implant price list](/dental-cost-guide?treatment=dental-implants) shows what named clinics publish, with a link to the source and the date we last checked. They are not quotes. A dentist can only price your case after examining you.

## Price is not the only question

Healing may take several months or longer, and implants can fail. Ask who will place the implant, what happens if it fails, and what the guarantee covers. Smoking may lower the chance of success. Keep a record of the implant's brand and model.

A [bridge](/treatments/dental-bridge) or [denture](/treatments/dentures) may also be an option.''',
        references=[ref.IMPLANTS, ref.DENTURES], faqs=[],
    ),
    dict(
        slug='what-causes-bleeding-gums', title='What causes bleeding gums?',
        category='Gum Diseases', treatment='gum-treatment',
        excerpt='Bleeding when you brush is often an early sign of gum disease, and early gum disease can often be reversed.',
        content='''Blood on your toothbrush is common, but it is not something to ignore. It is often an early sign of gum disease.

## Why it happens

Plaque is a sticky film of bacteria that builds up on teeth. If it is not cleaned off, it irritates the gums, which become red, swollen and quick to bleed. Plaque can also harden into tartar, which brushing cannot remove.

## What raises the risk

- smoking or other tobacco use, the most significant risk factor
- diabetes
- older age
- family history

## What you can do now

- Keep brushing gently, twice a day, with fluoride toothpaste.
- Clean between your teeth every day.
- Spit after brushing, but do not rinse.
- If you use tobacco, try to stop.

Early gum disease can often be reversed this way.

## See a dentist

Book a visit if your gums bleed when you brush or eat hard food, if they are painful or swollen, or if you have lasting bad breath.

**Go urgently** if your teeth are getting loose, your gums are very sore and swollen, or you have a lump, ulcer or red patch in your mouth.

Read more about [gum disease treatment](/treatments/gum-treatment).''',
        references=[ref.GUM, ref.GUM_NIDCR, ref.BRUSHING], faqs=[],
    ),
    dict(
        slug='how-to-prevent-cavities', title='How can you prevent cavities?',
        category='Oral Hygiene', treatment='dental-filling',
        excerpt='Daily habits that protect your teeth, and the early stage when decay can still be reversed.',
        content='''Untreated tooth decay in permanent teeth is the most common health condition in the world, according to the World Health Organization. Much of it can be prevented.

## How a cavity forms

Bacteria in your mouth turn sugars and starches into acid. The acid takes minerals out of the tooth surface. Each sugary snack or drink starts another attack. If the tooth loses more minerals than it can replace, a hole forms.

Before that point, saliva and fluoride can repair the surface.

## Five habits that help

1. **Brush twice a day for about two minutes**, last thing at night and at one other time.
2. **Use fluoride toothpaste.** Adults need at least 1,350 ppm fluoride. The amount is printed on the pack.
3. **Spit, do not rinse.** Rinsing washes away the fluoride.
4. **Clean between your teeth** every day.
5. **Have sugar less often.** Sweet tea, soft drinks and frequent snacks all count.

## Children

Help or watch children brush until they are at least 7. Ask your dentist about sealants when their permanent back teeth come through. See our [guide to children's teeth](/blog/caring-for-childrens-teeth).

## Regular check-ups

Early decay usually does not hurt, so a [check-up](/treatments/dental-checkup) is the way to find it in time.''',
        references=[ref.WHO, ref.DECAY, ref.BRUSHING], faqs=[],
    ),
    dict(
        slug='types-of-braces', title='What are the different types of braces?',
        category='Orthodontics', treatment='braces',
        excerpt='Metal, ceramic, self-ligating, lingual and clear aligners, explained simply.',
        content='''All braces work by putting gentle pressure on teeth so they move over time. The types differ in how they look, how they are cleaned and what they cost.

| Type | How visible | Can you take it out? |
|---|---|---|
| Metal | Most visible | No |
| Ceramic | Less visible, tooth-coloured brackets | No |
| Self-ligating | Similar to metal or ceramic | No |
| Lingual | Hidden behind the teeth | No |
| Clear aligners | Hard to notice | Yes |

An orthodontist needs to examine you before saying which types would work. Aligners may not suit every case.

## What to expect

- Fixed braces often stay on for one to two years.
- Visits are usually every six to eight weeks.
- Teeth can be sore for a few days after fitting.
- Avoid hard, sticky or crunchy food that can break a brace.
- Afterwards you need a **retainer**, or the teeth may move back.

## Comparing cost

Ask whether the price covers the whole treatment, including monthly visits, broken brackets, extractions and retainers. See [prices clinics publish for braces](/dental-cost-guide?treatment=braces).''',
        references=[ref.BRACES], faqs=[],
    ),
    dict(
        slug='is-teeth-whitening-safe', title='Is teeth whitening safe?',
        category='Cosmetic Dentistry', treatment='teeth-whitening',
        excerpt='Who should avoid it, what side effects to expect, and why the place you have it done matters.',
        content='''Whitening is safest when a dental professional checks your teeth first and carries out or supplies the treatment.

## Who should not have it

- anyone under 18
- people with unhealthy teeth or gums, until these are treated
- people who are pregnant or breastfeeding

It also will not change the colour of crowns, dentures or implants, so whitening the teeth around them can leave a mismatch.

## Possible side effects

- sensitivity to cold or sweet things
- sore gums or throat
- white patches on the gums

These usually last a short time. Tell your dentist if they bother you.

## Be careful with

Kits from online shops and whitening at beauty salons. The chemicals are strong, and without proper protection they can harm your teeth and gums.

## How long it lasts

Whitening is not permanent. Tea, coffee, red wine and smoking can stain teeth again.

If stains are the problem, a [professional cleaning](/treatments/teeth-cleaning) may be a sensible first step. Compare [whitening prices](/dental-cost-guide?treatment=teeth-whitening).''',
        references=[ref.WHITENING], faqs=[],
    ),
    dict(
        slug='when-should-wisdom-teeth-be-removed', title='When should wisdom teeth be removed?',
        category='Dental Care for Adults', treatment='wisdom-tooth-removal',
        excerpt='A wisdom tooth that causes no trouble can usually stay. These are the signs that it may need attention.',
        content='''Wisdom teeth usually come through in the teens or early twenties. If one is not causing problems, it is normally left alone and checked at routine visits.

## When removal may be suggested

A wisdom tooth may be stuck against another tooth or only partly through the gum. This can cause:

- pain and swelling
- repeated gum infection
- trapped food, decay or gum disease
- a cyst or an abscess

A dentist may take an X-ray to see how the tooth is lying.

## Recovery

Pain and swelling usually start to improve after a day or two, although some discomfort can last up to two weeks. Eat soft food, avoid smoking and alcohol, and follow the cleaning advice you are given.

## Get urgent help if

- bleeding does not stop
- pain or swelling is severe or getting worse
- you have a fever, a bad taste with pain, or feel unwell

Read about [the procedure and its risks](/treatments/wisdom-tooth-removal).''',
        references=[ref.WISDOM], faqs=[],
    ),
    dict(
        slug='dental-emergency-what-to-do', title='What to do in a dental emergency',
        category='Dental Emergencies', treatment=None,
        excerpt='When to go to hospital, how to save a knocked-out tooth, and what to do while you wait for a dentist.',
        content='''## Go to a hospital emergency department now if

- you find it hard to breathe, swallow or speak
- swelling is spreading in your mouth or neck, or around your eye
- you cannot open your mouth properly

In Nepal you can call **102** for an ambulance.

## A knocked-out adult tooth

Act quickly. The tooth can often be saved.

1. Hold it by the white part. Do not touch the root.
2. If it is dirty, rinse it gently in milk or saliva.
3. Try to put it back in the gap and bite gently on a clean cloth.
4. If you cannot, keep the tooth in milk or saliva.
5. See a dentist as soon as possible.

**Never put a baby tooth back in.** It could damage the adult tooth underneath.

## A dental abscess

Strong pain, a swollen face, a bad taste and fever can be signs of an abscess. It will not go away on its own. You need urgent treatment from a dentist.

## Toothache

See a dentist if it lasts more than two days, does not improve with painkillers, or comes with fever or swelling. While you wait, eat soft food and avoid very hot, cold or sweet things. A pharmacist can advise you on painkillers. Follow the dose on the pack, and do not give aspirin to children under 16.

## Find help

See [clinics that offer emergency care](/emergency). Call before you travel, because hours can change.''',
        references=[ref.KNOCKED_OUT, ref.ABSCESS, ref.TOOTHACHE], faqs=[],
    ),
    dict(
        slug='caring-for-childrens-teeth', title="Caring for your child's teeth",
        category='Dental Care for Children', treatment='childrens-dentistry',
        excerpt='How to brush, how much toothpaste to use, and when to ask for help, by age.',
        content='''Milk teeth matter. Decay can start as soon as teeth appear.

## Brushing by age

| Age | Toothpaste | Who brushes |
|---|---|---|
| First tooth to 3 years | A smear, at least 1,000 ppm fluoride | A parent |
| 3 to 6 years | A pea-sized amount, 1,000 ppm or more | Child, with a parent helping |
| 7 and over | 1,350 to 1,500 ppm | Child, with a parent checking |

Brush twice a day for about two minutes, once just before bed. Teach children to spit and not rinse.

## Making it easier

- Use a small, soft brush.
- Guide their hand in small circles.
- Use a timer or a favourite song.

## Protecting against decay

Keep sweets and sugary drinks occasional. Do not let sugar stay on teeth overnight. When permanent back teeth come through, ask about sealants, a covering that helps prevent decay.

## See a dentist

Go if you notice white, brown or black marks on the teeth, if your child has pain or sore, bleeding gums, or after any injury to the mouth.''',
        references=[ref.CHILDREN, ref.BRUSHING, ref.DECAY, ref.GUM], faqs=[],
    ),
    dict(
        slug='looking-after-dentures', title='Looking after dentures',
        category='Dental Care for Senior Citizens', treatment='dentures',
        excerpt='Daily cleaning, night-time care, and the signs that dentures need adjusting.',
        content='''Dentures need cleaning every day, and so does the mouth under them.

## Every day

- Take them out and brush them morning and evening with soft soap or washing-up liquid.
- Do not use toothpaste on them. It can cause damage.
- Clean them over a bowl of water or a towel, in case you drop them.
- Rinse them after meals.
- Brush your gums, tongue and any remaining teeth with fluoride toothpaste.

## At night

Take them out unless your dentist has told you to keep them in. Keep them in water or a denture-cleaning solution.

## See your dentist if

- they rub, click or feel loose
- you have sore patches
- you find eating or speaking difficult

Your mouth changes shape over time, so dentures may need adjusting or replacing. See [published denture prices](/dental-cost-guide?treatment=dentures).''',
        references=[ref.DENTURES], faqs=[],
    ),
    dict(
        slug='toothache-causes-and-relief', title='Toothache: what to do and when to see a dentist',
        category='Tooth Pain', treatment=None,
        excerpt='Safe ways to ease the pain while you wait, and the warning signs that need urgent care.',
        content='''Painkillers can hide toothache for a while, but they do not treat the cause.

## See a dentist if

- it lasts more than two days
- painkillers do not help
- you also have a fever, pain when biting, red gums or a bad taste
- your cheek or jaw is swollen

**Go to a hospital straight away** if swelling is near your eye or in your neck, or if you find it hard to breathe, swallow or speak.

## While you wait

- Eat soft food and chew on the other side.
- Avoid very hot, very cold and sweet things.
- Adults can rinse gently with salt water.
- Ask a pharmacist which painkiller suits you. Do not give aspirin to children under 16.

## What may be behind it

Common causes include [decay](/treatments/dental-filling), an infected tooth that needs [root canal treatment](/treatments/root-canal-treatment), a [wisdom tooth](/treatments/wisdom-tooth-removal) and an abscess. Only an examination can tell you which.''',
        references=[ref.TOOTHACHE, ref.ABSCESS, ref.ROOT_CANAL], faqs=[],
    ),
]
