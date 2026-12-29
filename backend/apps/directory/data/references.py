"""Every source here was opened and read on 2026-12-28."""


def _nhs(title, path):
    return {'title': title, 'publisher': 'NHS (UK)', 'url': f'https://www.nhs.uk/{path}/'}


ROOT_CANAL = _nhs('Root canal treatment', 'tests-and-treatments/root-canal-treatment')
BRACES = _nhs('Braces', 'tests-and-treatments/braces')
GUM = _nhs('Gum disease', 'conditions/gum-disease')
WISDOM = _nhs('Wisdom tooth removal', 'tests-and-treatments/wisdom-tooth-removal')
TOOTHACHE = _nhs('Toothache', 'symptoms/toothache')
ABSCESS = _nhs('Dental abscess', 'conditions/dental-abscess')
DENTURES = _nhs('Dentures (false teeth)', 'tests-and-treatments/dentures')
WHITENING = _nhs('Teeth whitening', 'tests-and-treatments/teeth-whitening')
BRUSHING = _nhs('How to keep your teeth clean', 'live-well/healthy-teeth-and-gums/how-to-keep-your-teeth-clean')
CHILDREN = _nhs("Children's teeth", 'live-well/healthy-teeth-and-gums/taking-care-of-childrens-teeth')
KNOCKED_OUT = _nhs('Knocked-out tooth', 'conditions/knocked-out-tooth')
DECAY = {'title': 'Tooth Decay', 'publisher': 'National Institute of Dental and Craniofacial Research (US)',
         'url': 'https://www.nidcr.nih.gov/health-info/tooth-decay'}
GUM_NIDCR = {'title': 'Periodontal (Gum) Disease', 'publisher': 'National Institute of Dental and Craniofacial Research (US)',
             'url': 'https://www.nidcr.nih.gov/health-info/gum-disease'}
WHO = {'title': 'Oral health', 'publisher': 'World Health Organization',
       'url': 'https://www.who.int/news-room/fact-sheets/detail/oral-health'}
IMPLANTS = {'title': 'Dental Implants: What You Should Know', 'publisher': 'Food and Drug Administration (US)',
            'url': 'https://www.fda.gov/medical-devices/dental-devices/dental-implants-what-you-should-know'}
