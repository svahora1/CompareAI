import re
from difflib import SequenceMatcher


# --------------------------------------------------
# 1. CLEAN PRODUCT NAMES
# --------------------------------------------------

def clean_product_name(name):
    name = (name or "").lower()
    name = re.sub(r"[^a-z0-9\s]", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


# --------------------------------------------------
# 2. EXTRACT MODEL NUMBERS
# --------------------------------------------------

def get_model_numbers(name):
    matches = re.findall(
        r"(?<![a-z0-9])([a-z]{1,6})[-\s]?(\d{2,}[a-z0-9]*)(?![a-z0-9])",
        (name or "").lower()
    )

    return {
        letters + numbers
        for letters, numbers in matches
    }


# --------------------------------------------------
# 3. DETECT SPECIFIC IPHONE MODEL
# --------------------------------------------------

def get_iphone_model(name):
    """
    Detects iPhone generations and variants:
    iPhone 5s, iPhone 6, iPhone 11,
    iPhone 16, iPhone 16 Plus,
    iPhone 16 Pro, iPhone 16 Pro Max,
    iPhone 16e.
    """

    title = clean_product_name(name)

    match = re.search(
        r"\biphone\s*(\d{1,2})\s*(pro\s*max|promax|pro|plus|mini|s|c|e)?\b",
        title
    )

    if not match:
        return None

    generation = match.group(1)
    variant = (match.group(2) or "").replace(" ", "")

    return f"iphone{generation}{variant}"

# --------------------------------------------------
# 4. DETECT NETWORK LOCK STATUS
# --------------------------------------------------

def get_network_lock_status(name):

    title = clean_product_name(name)

    unlocked_patterns = [
        r"\bunlocked\b",
        r"\bfactory unlocked\b",
        r"\bsim free\b",
        r"\bno sim lock\b",
    ]

    locked_patterns = [
        r"\blocked\b",
        r"\bcarrier locked\b",
        r"\bnetwork locked\b",
        r"\bsim locked\b",
        r"\blocked to\b",
    ]

    if any(re.search(pattern, title) for pattern in unlocked_patterns):
        return "Unlocked"

    if any(re.search(pattern, title) for pattern in locked_patterns):
        return "Locked"

    return "Not specified"


# --------------------------------------------------
# 5. DETECT PRODUCT CONDITION
# --------------------------------------------------

def get_product_condition(name):

    title = clean_product_name(name)

    if re.search(r"\b(open box|openbox)\b", title):
        return "Open Box"

    if re.search(r"\b(refurbished|renewed|remanufactured)\b", title):
        return "Refurbished"

    if re.search(r"\b(used|pre owned|preowned|second hand)\b", title):
        return "Used"

    if re.search(r"\b(new|brand new|sealed)\b", title):
        return "New"

    return "Not specified"


# --------------------------------------------------
# 6. DETECT PRODUCT BRAND
# --------------------------------------------------

KNOWN_BRANDS = [
    "sony", "apple", "samsung", "dell",
    "hp", "lenovo", "lg", "bose",
    "jbl", "asus", "acer", "google",
    "microsoft", "canon", "nikon",
    "logitech", "nintendo", "xiaomi",
    "oneplus", "philips", "panasonic",
    "beats", "anker", "skullcandy"
]


def get_product_brands(name):

    title = clean_product_name(name)

    return {
        brand for brand in KNOWN_BRANDS
        if re.search(r"\b" + re.escape(brand) + r"\b", title)
    }


# --------------------------------------------------
# 7. DETECT ACCESSORIES
# --------------------------------------------------



def is_accessory(name):

    title = clean_product_name(name)

    accessory_patterns = [
        # Replacement parts and components
        r"\b(replacement|spare)\b",
        r"\b(rear window|back glass|back cover|back panel)\b",
        r"\b(battery|batteries)\b",
        r"\b(motherboard|logic board)\b",
        r"\b(lcd|oled|display assembly|replacement screen)\b",
        r"\b(screen only|display only)\b",
        r"\b(camera module|charging port|flex cable)\b",
        r"\b(loudspeaker|earpiece speaker)\b",
        r"\b(headband assembly|headband replacement)\b",
        r"\b(topcase|trackpad replacement)\b",
        r"\b(keyboard replacement|keyboard assembly)\b",
        r"\b(ear pads|earpad|ear cushions|ear tips)\b",

        # Phone and computer accessories
        r"\b(screen protector|tempered glass)\b",
        r"\b(protective case|phone case|headphone case)\b",
        r"\b(charging cable|usb cable|charger only)\b",
        r"\b(adapter|phone holder|phone mount)\b",
        r"\b(magnets|glue preinstalled)\b",
        r"\b(wallet case|faux leather|folding cover)\b",
        r"\b(laptop sleeve|laptop bag|carrying case)\b",

        # Other accessory listings
        r"\b(dock only|remote only)\b",
        r"\b(for parts|parts only|repair only)\b",
        r"\b(dummy phone|display model)\b",


        r"\bcase\b",
        r"\bcovers?\b",


        r"\bscreen for\b",
        r"\bdisplay for\b",
        r"\blcd for\b",
        r"\boled for\b",
        r"\bphone screen\b",
        r"\btablet screen\b",
        r"\blaptop screen\b",
        r"\bscreen assembly\b",
        r"\bdisplay assembly\b",
        r"\bfront glass\b",
        r"\btouch digitizer\b",

        r"\binternal ear speaker\b",
        r"\bear speaker\b",
        r"\bearpiece speaker\b",
        r"\binternal speaker\b",
        r"\breplacement speaker\b",
        r"\bphone speaker\b",
        r"\bspeaker flex\b",

        r"\bear\s+speaker\b",
        r"\bearpiece\b",
        r"\binternal\s+speaker\b",
        r"\bspeaker\s+assembly\b",
        r"\bear\s+piece\b",
        r"\bspeaker\s+replacement\b",

    ]

    return any(
        re.search(pattern, title)
        for pattern in accessory_patterns
    )




# --------------------------------------------------
# 8. DETECT PRODUCT VARIANTS
# --------------------------------------------------

COLORS = [
    "black", "white", "blue", "red",
    "silver", "gold", "pink", "green",
    "purple", "gray", "grey",
    "midnight", "starlight", "beige"
]


def get_product_variants(name):

    title = clean_product_name(name)

    variants = {
        "color": None,
        "storage": None,
        "iphone_model": get_iphone_model(name),
        "network_lock": get_network_lock_status(name),
    }

    for color in COLORS:
        if re.search(r"\b" + re.escape(color) + r"\b", title):
            variants["color"] = color
            break

    storage = re.search(
        r"\b(32|64|128|256|512|1024|2048)\s*(gb|tb)\b",
        title
    )

    if storage:
        amount = int(storage.group(1))
        unit = storage.group(2)

        if unit == "tb":
            amount *= 1024

        variants["storage"] = f"{amount}gb"

    return variants


# --------------------------------------------------
# 9. EXCLUDE PARTS-ONLY LISTINGS
# --------------------------------------------------


def is_parts_only_listing(name):

    title = clean_product_name(name).lower()

    excluded_patterns = [
        r"\bfor parts\b",
        r"\bparts only\b",
        r"\bnot working\b",
        r"\bfaulty\b",
        r"\bbroken\b",
        r"\bdamaged\b",
        r"\bspares or repair\b",
        r"\bspares and repairs\b",
        r"\bcracked screen\b",
        r"\bdoes not turn on\b",
        r"\bnot turning on\b",
        r"\bdefective\b",
        r"\bsmall crack\b",
        r"\bcrack(?:ed)?\b",
    ]

    return any(
        re.search(pattern, title)
        for pattern in excluded_patterns
    )



# --------------------------------------------------
# 10. CALCULATE PRODUCT SIMILARITY
# --------------------------------------------------

def calculate_similarity(search_name, product_name):

    search_clean = clean_product_name(search_name)
    product_clean = clean_product_name(product_name)

    if not search_clean or not product_clean:
        return 0

    if is_parts_only_listing(product_name):
        return 0

    # Check brands.
    search_brands = get_product_brands(search_name)
    product_brands = get_product_brands(product_name)

    if search_brands and product_brands:
        if not search_brands.intersection(product_brands):
            return 0

    # Check model numbers.
    search_models = get_model_numbers(search_name)
    product_models = get_model_numbers(product_name)

    if search_models and product_models:
        if not search_models.intersection(product_models):
            return 0

    # Strict iPhone model matching.
    search_iphone = get_iphone_model(search_name)
    product_iphone = get_iphone_model(product_name)

    if search_iphone:
        # Reject a different iPhone generation or variant.
        if search_iphone != product_iphone:
            return 0

    # Reject accessory vs main product mismatches.
    search_accessory = is_accessory(search_name)
    product_accessory = is_accessory(product_name)

    if search_accessory != product_accessory:
        return 0

    # Check product variants.
    search_variants = get_product_variants(search_name)
    product_variants = get_product_variants(product_name)

    # Storage capacity.
    search_storage = search_variants["storage"]
    product_storage = product_variants["storage"]

    if search_storage and product_storage:
        if search_storage != product_storage:
            return 0

    # Network lock.
    search_lock = search_variants["network_lock"]
    product_lock = product_variants["network_lock"]

    if search_lock == "Unlocked" and product_lock == "Locked":
        return 0

    if search_lock == "Locked" and product_lock == "Unlocked":
        return 0

    if search_lock == "Not specified" and product_lock == "Locked":
        return 0

    # Calculate text similarity.
    search_words = set(search_clean.split())
    product_words = set(product_clean.split())

    common_words = search_words.intersection(product_words)

    sequence_similarity = SequenceMatcher(
        None,
        search_clean,
        product_clean
    ).ratio()

    word_similarity = (
        len(common_words) / len(search_words)
        if search_words else 0
    )

    similarity = max(
        sequence_similarity,
        word_similarity * 0.85
    )

    # Reward exact model number matches.
    if search_models and search_models.intersection(product_models):
        similarity = max(similarity, 0.80)

    # Reward exact iPhone model matches.
    if search_iphone and search_iphone == product_iphone:
        similarity = max(similarity, 0.85)

    # Small penalty for different colours.
    search_color = search_variants["color"]
    product_color = product_variants["color"]

    if search_color and product_color:
        if search_color != product_color:
            similarity *= 0.90

    return round(similarity * 100, 2)
# --------------------------------------------------
# 11. MATCH PRODUCTS FROM DATABASE
# --------------------------------------------------

def match_products(product_name, threshold=65):

    from .models import Product

    matched_products = []

    if not product_name or not product_name.strip():
        return matched_products

    products = Product.objects.all()

    for product in products:

        similarity = calculate_similarity(
            product_name,
            product.name
        )

        if similarity >= threshold:

            matched_products.append({
                "product": product,
                "similarity": similarity,
                "condition": get_product_condition(product.name)
            })

    matched_products.sort(
        key=lambda x: x["similarity"],
        reverse=True
    )

    return matched_products


def is_vague_listing_title(title, query):
    """
    Reject listings where the only extra title information
    is vague wording such as 'normal' or 'standard'.
    Works across different product categories.
    """

    title_words = set(re.findall(r"[a-z0-9]+", title.lower()))
    query_words = set(re.findall(r"[a-z0-9]+", query.lower()))

    extra_words = title_words - query_words

    vague_words = {
        "normal",
        "standard",
        "regular",
        "generic",
        "basic",
        "ordinary",
    }

    return bool(extra_words) and extra_words.issubset(vague_words)

def has_unrequested_model_variant(title, query):

    title = clean_product_name(title)
    query = clean_product_name(query)

    query_models = get_model_numbers(query)

    model_variants = {
        "fe",
        "plus",
        "ultra",
        "pro",
        "max",
        "mini",
        "lite",
        "se",
        "edge",
        "fold",
        "flip",
        "neo",
    }

    for model in query_models:

        pattern = (
            r"\b" + re.escape(model) +
            r"\s+(" +
            "|".join(model_variants) +
            r")\b"
        )

        match = re.search(pattern, title)

        if match:
            variant = match.group(1)

            # Allow the variant if the user searched for it.
            if variant not in query.split():
                return True

    return False




def is_valid_product_title(title, query):
    if not title or not query:
        return False

    title = clean_product_name(title)
    query = clean_product_name(query)

    if not title or not query:
        return False

    # Reject accessories and replacement parts
    if is_accessory(title):
        return False

    if is_parts_only_listing(title):
        return False

    # Reject unrequested variants such as FE, Plus and Ultra
    if has_unrequested_model_variant(title, query):
        return False

    query_models = get_model_numbers(query)
    title_models = get_model_numbers(title)

    # If the search contains a model number, require a matching model
    if query_models:
        if not query_models.intersection(title_models):
            return False

    else:
        # For products without model numbers, allow some title variation
        query_words = set(query.split())
        title_words = set(title.split())

        important_words = {
            word for word in query_words if len(word) > 1
        }

        if not important_words:
            return False

        matched_words = important_words.intersection(title_words)
        coverage = len(matched_words) / len(important_words)

        if coverage < 0.60:
            return False

    # Reject vague-only additions
    title_words = set(title.split())
    query_words = set(query.split())

    extra_words = title_words - query_words

    vague_words = {
        "normal", "standard", "regular",
        "generic", "basic", "ordinary",
    }

    if extra_words and extra_words.issubset(vague_words):
        return False

    return True







def get_listing_defects(details):
    """
    Detect possible physical or functional defects
    mentioned in an eBay listing description.

    Avoid false positives from warranty exclusions
    and explicitly denied defects.
    """
    import re
    from html import unescape

    if not details:
        return []

    description = details.get("description") or ""
    condition_description = details.get("conditionDescription") or ""

    text = unescape(description + " " + condition_description)

    # Remove HTML tags.
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize text.
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    defect_patterns = [
        r"\blcd pixel\b",
        r"\bdead pixels?\b",
        r"\bstuck pixels?\b",
        r"\blcd shadow\b",
        r"\bscreen burn(?:-in)?\b",
        r"\bburn marks?\b",
        r"\bcracked screen\b",
        r"\bcracked display\b",
        r"\bcracked back glass\b",
        r"\bbroken screen\b",
        r"\bwater damage\b",
        r"\bbattery needs replacement\b",
        r"\bdefective battery\b",
        r"\bnot fully functional\b",
        r"\bdoes not work\b",
        r"\bnot working\b",
    ]

    exclusion_phrases = [
        "not covered",
        "not included",
        "warranty excludes",
        "warranty does not cover",
    ]

    negation_phrases = [
        "no water damage",
        "no screen burn",
        "no dead pixels",
        "no stuck pixels",
        "no cracked screen",
        "no cracked display",
        "no broken screen",
        "without water damage",
        "without screen damage",
    ]

    found_defects = []

    for pattern in defect_patterns:
        for match in re.finditer(pattern, text):

            # Examine surrounding text.
            start = max(0, match.start() - 100)
            end = min(len(text), match.end() + 100)

            context = text[start:end]

            # Ignore warranty exclusions.
            if any(
                phrase in context
                for phrase in exclusion_phrases
            ):
                continue

            # Ignore explicitly denied defects.
            if any(
                phrase in context
                for phrase in negation_phrases
            ):
                continue

            defect = pattern.strip(r"\b")

            if defect not in found_defects:
                found_defects.append(defect)

    return found_defects


def is_valid_ebay_item_details(details, product_name):
    """
    Verify eBay listing category, model variant,
    structured defects, and description defects.
    """

    if not details:
        return False

    # 1. Reject accessories and replacement parts.
    category_path = details.get("categoryPath", "")

    category_parts = [
        part.strip().lower()
        for part in category_path.split("|")
        if part.strip()
    ]

    if category_parts:
        leaf_category = category_parts[-1]

        accessory_category_terms = [
            "accessories",
            "cases",
            "covers",
            "skins",
            "screen protectors",
            "replacement screens",
            "replacement parts",
            "parts",
            "components",
        ]

        if any(
            term in leaf_category
            for term in accessory_category_terms
        ):
            return False

    # 2. Check product aspects.
    aspects = details.get("localizedAspects") or []

    for aspect in aspects:

        aspect_name = (
            aspect.get("name") or ""
        ).strip().lower()

        aspect_value = aspect.get("value") or ""

        # Reject unrequested model variants.
        if aspect_name == "model":
            if has_unrequested_model_variant(
                aspect_value,
                product_name
            ):
                return False

        # 3. Reject explicitly reported structured defects.
        if aspect_name in {
            "imperfection",
            "defect",
            "defects",
            "damage",
        }:

            defect_value = str(aspect_value).strip().lower()

            acceptable_values = {
                "",
                "none",
                "no",
                "no defects",
                "not applicable",
                "n/a",
                "na",
            }

            if defect_value not in acceptable_values:
                print(
                    f"Rejected: reported defect "
                    f"{aspect_name} = {aspect_value}"
                )
                return False

    # 4. Reject defects found in the description.
    detected_defects = get_listing_defects(details)

    if detected_defects:
        print(
            "Rejected: listing description reports defects:",
            detected_defects
        )
        return False

    return True


def is_valid_ebay_item_details(details, product_name):
    """
    Verify eBay listing category, model variant,
    and explicitly reported defects.
    """

    if not details:
        return False

    # 1. Reject accessory and replacement-part categories.
    category_path = details.get("categoryPath", "")

    category_parts = [
        part.strip().lower()
        for part in category_path.split("|")
        if part.strip()
    ]

    if category_parts:
        leaf_category = category_parts[-1]

        accessory_category_terms = [
            "accessories",
            "cases",
            "covers",
            "skins",
            "screen protectors",
            "replacement screens",
            "replacement parts",
            "parts",
            "components",
        ]

        if any(term in leaf_category for term in accessory_category_terms):
            return False

    # 2. Check product aspects.
    aspects = details.get("localizedAspects") or []

    for aspect in aspects:
        aspect_name = (aspect.get("name") or "").strip().lower()
        aspect_value = aspect.get("value") or ""

        # Reject unrequested model variants.
        if aspect_name == "model":
            if has_unrequested_model_variant(
                aspect_value, product_name
            ):
                return False

        # 3. Reject explicitly reported defects.
        if aspect_name in {
            "imperfection",
            "defect",
            "defects",
            "damage",
        }:
            defect_value = str(aspect_value).strip().lower()

            acceptable_values = {
                "",
                "none",
                "no",
                "no defects",
                "not applicable",
                "n/a",
                "na",
            }

            if defect_value not in acceptable_values:
                print(
                    f"Rejected: reported defect "
                    f"{aspect_name} = {aspect_value}"
                )
                return False

    return True




# --------------------------------------------------
# 12. MATCH PRODUCTS FROM EBAY
# --------------------------------------------------




def match_ebay_products(product_name, ebay_products, threshold=55):

    from .services.ebay import get_ebay_item

    matched_products = []

    rejected_accessory = 0
    rejected_parts = 0
    rejected_title = 0
    rejected_similarity = 0
    rejected_details = 0
    retrieved_details = 0

    if not product_name or not product_name.strip():
        return matched_products

    print("\n========== EBAY MATCHING DEBUG ==========")
    print("Search:", product_name)
    print("Listings received:", len(ebay_products))

    for item in ebay_products:

        ebay_title = item.get("title", "")

        if not ebay_title:
            continue

        if is_accessory(ebay_title):
            rejected_accessory += 1
            print("REJECTED ACCESSORY:", ebay_title)
            continue

        if is_parts_only_listing(ebay_title):
            rejected_parts += 1
            print("REJECTED PARTS:", ebay_title)
            continue

        if not is_valid_product_title(ebay_title, product_name):
            rejected_title += 1
            print("REJECTED TITLE:", ebay_title)
            continue

        similarity = calculate_similarity(
            product_name,
            ebay_title
        )

        if similarity < threshold:
            rejected_similarity += 1
            print(
                "REJECTED SIMILARITY:",
                ebay_title,
                "| Score:",
                similarity
            )
            continue

        product_details = item.copy()

        item_id = item.get("itemId")

        if item_id:
            try:
                details = get_ebay_item(item_id)

                if not is_valid_ebay_item_details(
                    details, product_name
                ):
                    rejected_details += 1
                    print(
                        "REJECTED DETAILS:",
                        ebay_title
                    )
                    continue

                product_details.update(details)
                retrieved_details += 1

                print("SUCCESSFULLY RETRIEVED:", ebay_title)

            except Exception as e:
                print("DETAIL ERROR:", ebay_title, e)

        review_data = (
            product_details.get("primaryProductReviewRating")
            or {}
        )

        average_rating = review_data.get("averageRating")
        review_count = review_data.get("reviewCount")

        try:
            average_rating = (
                float(average_rating)
                if average_rating is not None
                else None
            )
        except (TypeError, ValueError):
            average_rating = None

        try:
            review_count = (
                int(review_count)
                if review_count is not None
                else None
            )
        except (TypeError, ValueError):
            review_count = None

        product_details["averageRating"] = average_rating
        product_details["reviewCount"] = review_count

        matched_products.append({
            "product": product_details,
            "similarity": similarity,
            "condition": (
                product_details.get("condition")
                or get_product_condition(ebay_title)
            ),
            "product_rating": average_rating,
            "review_count": review_count,
        })

    matched_products.sort(
        key=lambda x: x["similarity"],
        reverse=True
    )

    print("\n========== MATCHING SUMMARY ==========")
    print("Accessories rejected:", rejected_accessory)
    print("Parts rejected:", rejected_parts)
    print("Titles rejected:", rejected_title)
    print("Similarity rejected:", rejected_similarity)
    print("Details rejected:", rejected_details)
    print("Details retrieved:", retrieved_details)
    print("Final matching products:", len(matched_products))
    print("======================================\n")

    return matched_products



def filter_new_ebay_products(matched_products):

    new_products = []

    for result in matched_products:

        item = result.get("product", {})

        condition = str(
            item.get("condition", "")
        ).strip().lower()

        condition_id = str(
            item.get("conditionId", "")
        )

        title = str(
            item.get("title", "")
        ).lower()

        is_new = (
            condition_id == "1000"
            or condition in ["new", "neuf"]
        )

        title_indicates_used = any(
            phrase in title
            for phrase in [
                "used",
                "pre-owned",
                "preowned",
                "refurbished",
                "renewed",
                "like new",
                "open box"
            ]
        )

        if is_new and not title_indicates_used:
            new_products.append(result)

    return new_products