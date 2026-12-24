"""Questions shoppers (and AI assistants) really ask, with answers that match
what the shops actually do. Shown on the page *and* published as FAQPage
structured data, so a search engine or chatbot quoting the answer quotes the
same words a visitor can read.

Only facts the site already states elsewhere belong here. If a policy changes
(delivery time, exchange window, payment methods) change it here too.
"""

import json

APPAREL_FAQ = [
    ("How long does delivery take?",
     "Gym wear arrives in 2 to 5 days, tracked from our door to yours. Delivery is a flat rate, and free once your order passes the free-shipping amount shown in the shop. Clothing ships free inside Saudi Arabia."),
    ("What if I order the wrong size?",
     "Wrong size is an easy fix. Keep it unworn with the tags on and we will exchange it within 14 days."),
    ("How do I choose my size?",
     "Message us on WhatsApp with your height and weight and we will tell you which size to take."),
    ("How can I pay?",
     "Pay cash on delivery or by card online through our secure payment page. You do not need an account."),
    ("Which countries do you deliver to?",
     "We deliver gym wear across Egypt and to Saudi Arabia. Choose your country at the top of the shop and prices update to your currency."),
]

SUPPLEMENTS_FAQ = [
    ("Where do you deliver supplements?",
     "HanyFit Supplements delivers inside Egypt. Choose your flavour and size, add to the bag and check out with your address."),
    ("Do I need an account to order?",
     "No. You can search, build your bag and check out without creating an account or logging in."),
    ("How can I pay?",
     "Pay cash on delivery or by card online through our secure payment page."),
    ("How do I track my order?",
     "Open the Track order page and enter your order number with the phone number you used at checkout."),
    ("Which protein or creatine should I choose?",
     "Message Coach Hany's team on WhatsApp with your goal and training and we will point you to the right product."),
]


def faq_jsonld(faqs):
    """FAQPage JSON-LD, safe to embed inside a <script> tag."""
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
