from . import references as ref

ASK = '''## Questions to ask the clinic

- What exactly is included in the price, and what could cost extra?
- How many visits will it take?
- What are the other options for my case, including doing nothing for now?
- What should I do if something goes wrong after I leave?
'''

# slug, name, Nepali name, service category, aliases, summary, content, references, questions
TREATMENTS = [
    dict(
        slug='dental-checkup', name='Dental check-up', name_ne='दाँत जाँच', category='other',
        aliases=['dental checkup', 'check up', 'checkup', 'dental consultation', 'consultation', 'दन्त परामर्श'],
        summary='An examination of your teeth, gums and mouth to find problems early and plan any treatment.',
        content='''## What a check-up is for

Early tooth decay usually causes no symptoms, so you can have a problem without feeling it. A dentist can see the early signs during a regular check-up, when decay may still be stopped or reversed.

## What usually happens

The dentist looks at your teeth and gums, asks about your general health and any symptoms, and may suggest an X-ray to see what is hidden between or under the teeth. You should leave knowing what was found, what needs treatment now and what can wait.

''' + ASK, references=[ref.DECAY, ref.GUM],
        faqs=[('How often should I have a check-up?', 'It depends on your own risk, so ask your dentist how soon to come back. NHS guidance is to see a dentist if you have not had a check-up for 2 years, or 1 year if you are under 18.')],
    ),
    dict(
        slug='teeth-cleaning', name='Teeth cleaning and scaling', name_ne='दाँत सफाइ', category='cleaning',
        aliases=['scaling', 'scaling and polishing', 'teeth cleaning', 'dental cleaning', 'cleaning', 'polishing', 'दाँत सफा'],
        summary='Removal of plaque and hardened tartar that brushing at home cannot remove.',
        content='''## Why it is done

Plaque is a sticky film of bacteria that forms on teeth. If it is not removed it can harden into tartar, and only a professional cleaning can take tartar off. Plaque and tartar can lead to gum disease.

## Routine cleaning and deep cleaning are different

Routine scaling and polishing cleans the visible part of the teeth and the gum line. If you have gum disease, the dentist may recommend scaling and root planing, a deeper cleaning below the gums. The two are priced differently, so check which one a quote is for.

## Looking after your teeth between visits

Brush twice a day with a fluoride toothpaste for about two minutes, and clean between your teeth every day.

''' + ASK, references=[ref.GUM_NIDCR, ref.GUM, ref.BRUSHING],
        faqs=[('Can I remove tartar at home?', 'No. Once plaque has hardened into tartar, only a professional cleaning can remove it. Brushing and cleaning between your teeth stop new plaque from hardening.')],
    ),
    dict(
        slug='dental-filling', name='Dental filling', name_ne='दाँत भर्ने', category='filling',
        aliases=['filling', 'fillings', 'tooth filling', 'cavity', 'cavity filling', 'composite filling', 'दाँतको प्वाल'],
        summary='Repairs a cavity by removing the decayed part of the tooth and filling the space.',
        content='''## When a filling is needed

Tooth decay starts when bacteria turn sugars and starches into acid that attacks the tooth. In the earliest stage, before a hole forms, fluoride may stop or reverse it. Once there is a cavity, dentists commonly treat it with a filling.

## What happens

The dentist removes the decayed tooth tissue and restores the tooth with a filling material. Clinics offer different materials, and the price often depends on the material and the size of the cavity.

## If a cavity is left alone

Untreated decay can cause pain, infection and tooth loss.

''' + ASK, references=[ref.DECAY],
        faqs=[('Does every cavity hurt?', 'No. Early decay usually has no symptoms. Pain or sensitivity to sweet, hot or cold things tends to come later.')],
    ),
    dict(
        slug='root-canal-treatment', name='Root canal treatment', name_ne='रुट क्यानल उपचार', category='rootcanal',
        aliases=['root canal', 'rct', 'root canal therapy', 'endodontics', 'रुट क्यानल', 'आरसीटी'],
        summary='Removes infection from inside a tooth so that the tooth can be kept.',
        content='''## What it is for

The soft part inside a tooth, the pulp, can become infected because of decay, gum disease, a crack or an abscess. Root canal treatment removes the infection, then the tooth is cleaned and sealed. Without it, an infected tooth may have to be taken out.

## What happens

1. The dentist usually numbs the area with a local anaesthetic. You stay awake.
2. A small hole is made in the tooth and the infected pulp is removed.
3. The inside of the tooth is cleaned and shaped.
4. The tooth is filled and sealed. You may have a temporary filling between visits.

It often takes two or more appointments. A badly damaged tooth may also need a crown, which is usually a separate cost.

## Afterwards

Your mouth may stay numb for several hours. The area can be swollen and sore, and should improve within a couple of weeks. Contact your dentist if it does not.

## Why prices differ

Front teeth have a simpler shape than back teeth, so clinics often charge less for them. Ask whether X-rays, the final filling and a crown are included.

''' + ASK, references=[ref.ROOT_CANAL],
        faqs=[
            ('Does root canal treatment hurt?', 'A local anaesthetic is normally used, so you should not feel pain during the treatment. Soreness and swelling afterwards are common and should settle within a couple of weeks.'),
            ('Will I need a crown?', 'You may, if the tooth was badly infected or weakened. Ask before you start, because the crown is often priced separately.'),
        ],
    ),
    dict(
        slug='tooth-extraction', name='Tooth extraction', name_ne='दाँत निकाल्ने', category='extraction',
        aliases=['extraction', 'tooth removal', 'teeth removal', 'pull tooth', 'दाँत झिक्ने'],
        summary='Removal of a tooth that cannot be saved or is causing problems.',
        content='''## When it may be suggested

A tooth may need to come out when decay, infection or gum disease has gone too far to treat it another way. Ask whether the tooth could be saved, for example with a filling or root canal treatment.

## After an extraction

Follow the instructions your dentist gives you. Contact the clinic urgently if bleeding does not stop, or if pain and swelling are severe or getting worse.

## Replacing the tooth

Depending on which tooth it is, a denture, bridge or implant may be possible once the area has healed.

''' + ASK, references=[ref.ROOT_CANAL, ref.WISDOM, ref.DENTURES], faqs=[],
    ),
    dict(
        slug='wisdom-tooth-removal', name='Wisdom tooth removal', name_ne='बुद्धि बङ्गारा निकाल्ने', category='extraction',
        aliases=['wisdom tooth', 'wisdom teeth', 'impacted tooth', 'wisdom tooth extraction', 'बुद्धि बङ्गारा'],
        summary='Removal of a back tooth that is stuck, partly covered by gum or causing problems.',
        content='''## When removal is considered

Wisdom teeth sometimes do not have room to come through. A stuck or partly covered tooth can lead to pain, gum infection, decay, gum disease, a cyst or an abscess. A wisdom tooth that causes no problems is usually left alone and checked at routine visits.

## What happens

The dentist may take an X-ray first. The area is normally numbed with a local anaesthetic. The gum may be opened, and the tooth is taken out whole or in pieces. Difficult cases may be referred to a surgeon.

## Recovery

Pain and swelling usually begin to improve after a day or two and can last up to two weeks. Eat soft food, keep the area clean as advised and do not smoke.

## Risks to discuss

Possible complications include a painful dry socket, infection, and numbness or tingling in the tongue, lip or chin that is usually temporary.

**Get urgent dental help** if bleeding does not stop, if pain or swelling is severe or getting worse, or if you have a fever or feel unwell.

''' + ASK, references=[ref.WISDOM],
        faqs=[('Do all wisdom teeth need to be removed?', 'No. If a wisdom tooth is not causing problems, it is usually left in place and checked at your routine visits.')],
    ),
    dict(
        slug='braces', name='Braces and orthodontics', name_ne='दाँतको तार (ब्रेसेस)', category='braces',
        aliases=['brace', 'orthodontics', 'orthodontic treatment', 'orthodontist', 'orthodontists', 'teeth straightening', 'aligners',
                 'clear aligners', 'invisible braces', 'metal braces', 'ceramic braces', 'ब्रेसेस', 'दाँतको तार', 'दाँत मिलाउने'],
        summary='Moves crowded, gapped or badly positioned teeth into a better position over time.',
        content='''## What braces can help with

Braces may be suggested when teeth are crowded or stick out, when there are large gaps, or when the upper and lower teeth do not meet well. They are most common in teenagers, but adults can have them too.

## Main types

| Type | How it works |
|---|---|
| Metal braces | Metal brackets are glued to the teeth and joined by a wire |
| Ceramic braces | Like metal braces, with tooth-coloured brackets |
| Self-ligating braces | The bracket holds the wire itself instead of using elastics |
| Clear aligners | Removable clear trays, changed in stages |
| Lingual braces | Fixed to the back of the teeth |

Not every type suits every case. An orthodontist needs to examine you first.

## During treatment

Fixed braces often stay on for one to two years, with a visit every six to eight weeks. Teeth can be sore for a few days after fitting. Clean around the braces carefully and avoid hard or sticky food that could break them.

## Afterwards

You will need to wear a retainer so the teeth do not move back. Ask whether the retainer is included in the price.

''' + ASK, references=[ref.BRACES],
        faqs=[
            ('Am I too old for braces?', 'Braces are most often fitted in teenagers, but adults can have them as well. An orthodontist can tell you what is possible in your case.'),
            ('Is a retainer included in the price?', 'It depends on the clinic. Ask, because a retainer is needed after braces come off and may be priced separately.'),
        ],
    ),
    dict(
        slug='dental-implants', name='Dental implants', name_ne='दन्त प्रत्यारोपण', category='implant',
        aliases=['dental implant', 'implant', 'implants', 'tooth implant', 'teeth implant', 'tooth replacement', 'डेन्टल इम्प्लान्ट', 'इम्प्लान्ट'],
        summary='A post placed in the jawbone to support a crown, bridge or denture in place of missing teeth.',
        content='''## What an implant is

An implant body is placed in the jawbone where the tooth root was. A connecting part, the abutment, joins it to the visible tooth, such as a crown. Healing can take several months or longer.

## Is it suitable for you?

Your general health affects whether an implant is a good option and how long healing takes. Smoking may slow healing and lower the chance of long-term success. A dentist has to examine you to say whether it is suitable.

## Risks to discuss

Complications can happen soon after placement or much later. They include damage to neighbouring teeth, infection around the implant, and the implant becoming loose or failing. Tell your dentist straight away if an implant feels loose or painful.

## Comparing prices

A quoted price may cover only the surgery, or the surgery with the abutment and crown. Bone grafts and sinus lifts are often extra. Compare the total for a finished tooth.

## Keep a record

Ask for the brand and model of your implant and keep it with your health records.

''' + ASK, references=[ref.IMPLANTS, ref.DENTURES],
        faqs=[
            ('Why do implant prices differ so much?', 'Quotes often cover different things. One may be for the surgery only and another may include the abutment and crown. The implant brand and any bone graft also change the total.'),
            ('Are there other ways to replace a missing tooth?', 'Yes. A bridge or a denture may also be possible. Ask your dentist to compare them for your case.'),
        ],
    ),
    dict(
        slug='teeth-whitening', name='Teeth whitening', name_ne='दाँत सेतो बनाउने', category='whitening',
        aliases=['whitening', 'teeth bleaching', 'tooth whitening', 'bleaching', 'laser whitening', 'दाँत टल्काउने'],
        summary='Lightens the colour of natural teeth using a whitening gel.',
        content='''## What it can and cannot do

Whitening lightens natural teeth. It does not change the colour of crowns, dentures or implants, and the effect is not permanent.

## Who should not have it

Whitening is not done for people under 18 or with unhealthy teeth or gums, and it is not recommended during pregnancy or breastfeeding. A dentist should check your mouth first.

## Options

- **At the clinic:** gel is applied by the dental team, sometimes with a laser, often in one visit.
- **At home, from a dentist:** you wear fitted trays with gel for a few weeks.

Kits from beauty salons or online shops can harm teeth and gums.

## Side effects

Teeth can become sensitive, and gums can be sore or show white patches for a short time.

''' + ASK, references=[ref.WHITENING],
        faqs=[('Is teeth whitening safe?', 'It is safest when a dental professional checks your mouth first and carries out or supplies the treatment. Short-term sensitivity and sore gums are possible.')],
    ),
    dict(
        slug='gum-treatment', name='Gum disease treatment', name_ne='गिजाको उपचार', category='other',
        aliases=['gum disease', 'gum treatment', 'periodontics', 'periodontist', 'deep cleaning', 'bleeding gums', 'gingivitis', 'गिजा'],
        summary='Treats infected, bleeding or swollen gums and helps stop damage to the bone around the teeth.',
        content='''## Signs of gum disease

Red, swollen or bleeding gums, bad breath, gums pulling away from the teeth, and loose teeth can all be signs. See a dentist if your gums bleed when you brush.

## Treatment

Treatment depends on how far the disease has gone. Early gum disease can often be reversed with daily brushing and cleaning between the teeth. Later stages may need deep cleaning below the gums, medicine or surgery.

## What raises the risk

Smoking and other tobacco use is the most significant risk factor. Diabetes, older age and family history also matter.

''' + ASK, references=[ref.GUM, ref.GUM_NIDCR],
        faqs=[('Should I stop brushing if my gums bleed?', 'No. Keep brushing gently and cleaning between your teeth, and see a dentist to find the cause.')],
    ),
    dict(
        slug='dental-crown', name='Dental crown', name_ne='दाँतको क्राउन', category='other',
        aliases=['crown', 'crowns', 'tooth cap', 'zirconia crown', 'cap', 'दाँतको खोल'],
        summary='A cap that covers a damaged or weakened tooth. Prices depend mainly on the material.',
        content='''## What it is for

A crown completely covers a tooth. It may be needed after root canal treatment if the tooth was badly infected, or to rebuild a tooth that is too damaged for a filling.

## Materials

Clinics in Nepal commonly list metal, metal-ceramic, all-ceramic and zirconia crowns. Ask why a material is recommended for your tooth, how long the clinic guarantees it, and whether the price is per tooth.

''' + ASK, references=[ref.ROOT_CANAL], faqs=[],
    ),
    dict(
        slug='dental-bridge', name='Dental bridge', name_ne='दाँतको ब्रिज', category='other',
        aliases=['bridge', 'bridges', 'fixed bridge'],
        summary='A fixed replacement for missing teeth, held by the teeth next to the gap.',
        content='''## What it is

A bridge is fixed to other teeth in your mouth and cannot be taken out. Dentures and implants are other ways to replace missing teeth.

## Comparing prices

Bridges are often priced per unit. Replacing one tooth can need three units: the missing tooth and one on each side. Ask for the full total.

''' + ASK, references=[ref.DENTURES], faqs=[],
    ),
    dict(
        slug='dentures', name='Dentures', name_ne='नक्कली दाँत', category='other',
        aliases=['denture', 'false teeth', 'complete denture', 'partial denture', 'कृत्रिम दाँत'],
        summary='Removable false teeth that replace some or all missing teeth.',
        content='''## Types

Complete dentures replace all upper or lower teeth. Partial dentures replace one or more missing teeth.

## Getting used to them

The dentist takes a mould or scan, and making the dentures usually takes a few weeks. It can take a few more weeks to get used to wearing them. See your dentist if they rub or feel loose.

## Care

Take dentures out at night unless your dentist says otherwise. Clean them every morning and evening with soft soap, not toothpaste, over a bowl of water in case you drop them. Keep cleaning your gums, tongue and remaining teeth.

''' + ASK, references=[ref.DENTURES], faqs=[],
    ),
    dict(
        slug='dental-veneers', name='Dental veneers', name_ne='भिनियर', category='other',
        aliases=['veneer', 'veneers', 'smile makeover', 'composite veneer', 'porcelain veneer', 'cosmetic dentistry'],
        summary='Thin coverings on the front of teeth to change their colour or shape.',
        content='''## Before you decide

Veneers are usually chosen for appearance. Ask whether some of your natural tooth has to be removed, because that cannot be undone. Also ask how long the veneer is expected to last, what a replacement costs, and whether a simpler option such as whitening would be enough.

Clinics list composite and porcelain veneers at very different prices, normally per tooth.

''' + ASK, references=[], faqs=[],
    ),
    dict(
        slug='childrens-dentistry', name="Children's dentistry", name_ne='बाल दन्त उपचार', category='other',
        aliases=['pediatric dentistry', 'paediatric dentistry', 'child dentist', 'kids dentist', 'pediatric dentist', 'milk teeth', 'बाल दन्त', 'बच्चाको दाँत'],
        summary='Dental care for babies, children and teenagers.',
        content='''## Looking after young teeth

Start brushing as soon as the first milk tooth appears. Use fluoride toothpaste twice a day: a smear up to age 3, and a pea-sized amount from 3 to 6. Help or watch your child until they are at least 7.

## Preventing decay

Limit sugary food and drinks. When permanent teeth come through, ask a dentist about sealants, which cover the chewing surfaces and can help prevent decay.

''' + ASK, references=[ref.CHILDREN, ref.BRUSHING, ref.DECAY],
        faqs=[('How much toothpaste should a child use?', 'A smear for children under 3, and a pea-sized amount from 3 to 6 years.')],
    ),
    dict(
        slug='dental-x-ray', name='Dental X-ray', name_ne='दाँतको एक्स-रे', category='xray',
        aliases=['x-ray', 'xray', 'x ray', 'opg', 'iopa', 'एक्स-रे'],
        summary='An image that shows decay, bone and roots that cannot be seen by looking in the mouth.',
        content='''## Why a dentist may ask for one

An X-ray can show decay, how a wisdom tooth is positioned, or bone loss caused by gum disease. A small X-ray shows a few teeth. A larger one shows the whole mouth.

Tell the dental team if you are or could be pregnant.

''' + ASK, references=[ref.DECAY, ref.GUM_NIDCR, ref.WISDOM], faqs=[],
    ),
]
