
import re
import math
import requests

from django.core.cache import cache


# =====================================================
# 1. CURRENCY CONVERSION
# =====================================================

def get_usd_to_cad_rate():
    """Get the latest USD/CAD reference rate, cached for 6 hours."""

    cache_key = "compareai_usd_to_cad_rate"
    cached_rate = cache.get(cache_key)

    if cached_rate is not None:
        return float(cached_rate)

    try:
        response = requests.get(
            "https://api.frankfurter.dev/v2/rate/USD/CAD",
            timeout=10
        )
        response.raise_for_status()

        data = response.json()
        rate = float(data["rate"])

        if rate <= 0:
            raise ValueError("Invalid exchange rate")

        cache.set(cache_key, rate, 21600)

        print(
            "USD to CAD rate:",
            rate,
            "| Date:",
            data.get("date")
        )

        return rate

    except Exception as e:
        print("Currency conversion error:", e)
        return None


def convert_to_cad(price, currency):
    """Convert supported currencies into CAD."""

    if price is None:
        return None

    try:
        price = float(price)
    except (TypeError, ValueError):
        return None

    if price <= 0:
        return None

    currency = str(currency or "").upper()

    if currency == "CAD":
        return round(price, 2)

    if currency == "USD":
        rate = get_usd_to_cad_rate()

        if rate is not None:
            return round(price * rate, 2)

    return None


# =====================================================
# 2. GENERAL HELPERS
# =====================================================

def read_money(value, default_currency="CAD"):
    """Read a price from a number or eBay price dictionary."""

    if value is None:
        return None, default_currency

    if isinstance(value, dict):
        amount = value.get("value", value.get("amount"))
        currency = value.get("currency") or default_currency
    else:
        amount = value
        currency = default_currency

    try:
        amount = float(
            str(amount).replace(",", "").replace("$", "").strip()
        )

        if amount <= 0:
            return None, str(currency).upper()

        return amount, str(currency).upper()

    except (TypeError, ValueError):
        return None, str(default_currency).upper()


def get_item_text(item):
    """Combine useful product text fields."""

    return " ".join([
        str(item.get("name") or ""),
        str(item.get("title") or ""),
        str(item.get("description") or ""),
        str(item.get("conditionDescription") or ""),
    ]).lower()


def is_phone_listing(item):
    """Identify likely mobile phone listings."""

    text = get_item_text(item)

    keywords = [
        "iphone",
        "smartphone",
        "smart phone",
        "cell phone",
        "mobile phone",
        "samsung galaxy",
        "google pixel",
        "oneplus phone",
    ]

    return any(keyword in text for keyword in keywords)


# =====================================================
# 3. BATTERY HEALTH
# =====================================================

def get_battery_health(item):
    """
    Extract battery health only when explicitly stated.
    Does not confuse storage capacity with battery health.
    """

    text_parts = [
        str(item.get("name") or ""),
        str(item.get("title") or ""),
        str(item.get("description") or ""),
        str(item.get("conditionDescription") or ""),
    ]

    specifications = item.get("specifications")

    if isinstance(specifications, dict):
        for key, value in specifications.items():
            if re.search(r"battery|batt", str(key), re.I):
                text_parts.append(str(value))

    elif isinstance(specifications, str):
        text_parts.append(specifications)

    text = " ".join(text_parts).lower()

    patterns = [
        r"battery\s*(?:health|capacity|condition)\s*[:\-]?\s*(?:>=|≥)?\s*(\d{1,3})\s*%",
        r"(?:>=|≥)?\s*(\d{1,3})\s*%\s*(?:battery|batt)",
        r"battery\s*(?:health|capacity|condition)\s*[:\-]?\s*(\d{1,3})\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            health = int(match.group(1))

            if 0 <= health <= 100:
                return health

    return None


# =====================================================
# 4. COSMETIC CONDITION
# =====================================================

def get_cosmetic_condition_score(item):
    """
    Estimate cosmetic condition from explicit listing language.

    This is a text-based estimate, not image inspection.
    """

    text = get_item_text(item)

    # Serious cosmetic damage.
    severe_patterns = [
        r"\bcracked screen\b",
        r"\bcracked display\b",
        r"\bbroken screen\b",
        r"\bcracked back glass\b",
        r"\bheavy scratches\b",
        r"\bdeep scratches\b",
        r"\bsevere scratches\b",
        r"\bmajor dents?\b",
    ]

    for pattern in severe_patterns:
        if re.search(pattern, text):
            return 15

    # Moderate cosmetic wear.
    moderate_patterns = [
        r"\bnoticeable scratches\b",
        r"\bvisible scratches\b",
        r"\bscratches on screen\b",
        r"\bsmall dents?\b",
        r"\bmoderate wear\b",
        r"\bmultiple scratches\b",
    ]

    for pattern in moderate_patterns:
        if re.search(pattern, text):
            return 65

    # Light cosmetic wear.
    light_patterns = [
        r"\blight scratches\b",
        r"\bfaint scratches\b",
        r"\bminor scratches\b",
        r"\bsmall scratches\b",
        r"\bminor scuffs\b",
        r"\blight wear\b",
        r"\bnormal signs of use\b",
    ]

    for pattern in light_patterns:
        if re.search(pattern, text):
            return 80

    # Explicitly excellent cosmetic condition.
    excellent_patterns = [
        r"\bpristine condition\b",
        r"\bno scratches\b",
        r"\bno visible scratches\b",
        r"\bexcellent cosmetic condition\b",
        r"\bflawless condition\b",
    ]

    for pattern in excellent_patterns:
        if re.search(pattern, text):
            return 100

    return None


# =====================================================
# 5. WARRANTY
# =====================================================

def get_warranty_score(item):
    """
    Estimate warranty value only when actual coverage
    and a duration are explicitly mentioned.
    """

    text = get_item_text(item)

    # Avoid counting warranty exclusions as coverage.
    if re.search(
        r"not covered|not included|warranty excludes|"
        r"does not cover",
        text
    ):
        coverage_text = re.sub(
            r"[^.]*?(?:not covered|not included|"
            r"warranty excludes|does not cover)[^.]*",
            " ",
            text
        )
    else:
        coverage_text = text

    match = re.search(
        r"(\d{1,3})\s*[- ]?\s*"
        r"(day|days|month|months|year|years)\s+"
        r"(?:limited\s+)?(?:manufacturer\s+)?"
        r"warranty",
        coverage_text
    )

    if not match:
        match = re.search(
            r"warranty.{0,50}?(\d{1,3})\s*"
            r"(day|days|month|months|year|years)",
            coverage_text
        )
    if not match:
        match = re.search(
            r"(\d{1,3})\s*[- ]?\s*"
            r"(day|days|month|months|year|years)\s+"
            r"coverage",
            coverage_text
        )
    if not match:
        return None

    duration = int(match.group(1))
    unit = match.group(2)

    if "year" in unit:
        days = duration * 365
    elif "month" in unit:
        days = duration * 30
    else:
        days = duration

    if days >= 365:
        return 100
    elif days >= 180:
        return 90
    elif days >= 90:
        return 80
    elif days >= 30:
        return 65
    else:
        return 40


# =====================================================
# 6. PRODUCT CONDITION
# =====================================================

def get_condition_score(item):
    """Score the advertised product condition."""

    condition = str(item.get("condition") or "").strip().lower()

    condition_scores = {
        "new": 100,
        "brand new": 100,
        "open box": 90,
        "certified refurbished": 90,
        "refurbished": 85,
        "seller refurbished": 80,
        "used": 65,
        "pre-owned": 65,
        "good": 70,
        "very good": 80,
        "excellent": 90,
        "like new": 90,
    }

    for label, score in condition_scores.items():
        if condition == label or condition.startswith(label + " "):
            return score

    if "new" in condition:
        return 100

    if "refurbished" in condition:
        return 80

    if "used" in condition or "pre-owned" in condition:
        return 65

    return None


# =====================================================
# 7. SELLER TRUST
# =====================================================

def get_seller_trust_score(item):
    """
    Use seller feedback percentage and feedback count.
    Apply Bayesian adjustment for sellers with few reviews.
    """

    percentage = item.get("seller_feedback_percentage")

    feedback_count = item.get(
        "seller_feedback_count",
        item.get("seller_feedback_score")
    )

    if percentage is None:
        return None

    try:
        percentage = min(max(float(percentage), 0), 100)
        feedback_count = max(int(feedback_count or 0), 0)

    except (TypeError, ValueError):
        return None

    if feedback_count == 0:
        return 50

    confidence = feedback_count / (feedback_count + 100)

    adjusted_score = (
        confidence * percentage
        + (1 - confidence) * 95
    )

    return round(adjusted_score, 2)

# =====================================================
# 8. RETURN POLICY
# =====================================================

def get_return_score(item):
    """Score return availability and return shipping."""

    returns = item.get("returns_accepted")

    if returns is None:
        return None

    if isinstance(returns, str):
        returns = returns.strip().lower() in {
            "true", "yes", "accepted"
        }

    if returns is True:
        score = 70
    else:
        score = 20

    period = item.get("return_period") or {}

    if isinstance(period, dict):
        try:
            days = int(period.get("value") or 0)

            if days >= 30:
                score = max(score, 100)
            elif days >= 14:
                score = max(score, 80)
            elif days >= 7:
                score = max(score, 60)

        except (TypeError, ValueError):
            pass

    payer = str(
        item.get("return_shipping_cost_payer") or ""
    ).upper()

    if payer == "SELLER" and returns is True:
        score = min(100, score + 10)

    elif payer == "BUYER" and returns is True:
        score = max(0, score - 10)

    return score


# =====================================================
# 9. SPECIFICATIONS
# =====================================================

def get_specification_score(item):
    """Score the availability of useful specifications."""

    specifications = item.get("specifications")

    if isinstance(specifications, dict):

        invalid_values = {
            "",
            "unknown",
            "n/a",
            "na",
            "none",
            "not available",
            "not specified",
            "null",
        }

        useful = 0

        for value in specifications.values():

            if value is None:
                continue

            if isinstance(value, str):
                if value.strip().lower() in invalid_values:
                    continue

            elif isinstance(value, (list, dict)):
                if not value:
                    continue

            useful += 1

    elif isinstance(specifications, str):

        useful = len([
            part for part in specifications.split(",")
            if part.strip()
        ])

    else:
        useful = 0

    if useful == 0:
        return None

    return min(useful * 20, 100)


# =====================================================
# 10. CUSTOMER RATING
# =====================================================

def get_rating_score(item):
    """
    Bayesian-adjusted product rating.

    A rating with very few reviews receives less confidence.
    """

    rating = item.get("rating")

    if rating is None:
        return None

    try:
        rating = min(max(float(rating), 0), 5)
        reviews = max(int(item.get("review_count") or 0), 0)

    except (TypeError, ValueError):
        return None

    if reviews == 0:
        return None

    prior_rating = 4.0
    prior_reviews = 50

    adjusted_rating = (
        reviews * rating + prior_reviews * prior_rating
    ) / (reviews + prior_reviews)

    return (adjusted_rating / 5) * 100


# =====================================================
# 11. REVIEW EVIDENCE
# =====================================================

def get_review_score(item, maximum_reviews):
    """Score review evidence using logarithmic scaling."""

    try:
        reviews = max(int(item.get("review_count") or 0), 0)
    except (TypeError, ValueError):
        return None

    if reviews <= 0 or maximum_reviews <= 0:
        return None

    return (
        math.log1p(reviews)
        / math.log1p(maximum_reviews)
    ) * 100


# =====================================================
# 12. DATABASE PRODUCT RECOMMENDATION
# =====================================================

def recommend_products(products):
    """
    Recommend products already stored in the Django database.
    """

    products = list(products)

    if not products:
        return []

    currencies = {
        (p.currency or "").upper()
        for p in products
    }

    if len(currencies) > 1:
        raise ValueError(
            "Cannot compare different currencies. "
            "Convert prices to one currency first."
        )

    valid_prices = [
        float(p.price)
        for p in products
        if p.price is not None and float(p.price) > 0
    ]

    if not valid_prices:
        raise ValueError("No valid product prices available.")

    min_price = min(valid_prices)
    max_reviews = max(
        [max(int(p.review_count or 0), 0) for p in products],
        default=0
    )

    results = []

    for product in products:

        price = (
            float(product.price)
            if product.price is not None else None
        )

        reviews = max(int(product.review_count or 0), 0)
        rating = float(product.rating or 0)

        price_score = (
            min(100, min_price / price * 100)
            if price and price > 0 else 0
        )

        if reviews > 0:
            adjusted_rating = (
                reviews * min(max(rating, 0), 5) + 50 * 4
            ) / (reviews + 50)

            rating_score = adjusted_rating / 5 * 100
        else:
            rating_score = 0

        review_score = (
            math.log1p(reviews) / math.log1p(max_reviews) * 100
            if max_reviews > 0 and reviews > 0 else 0
        )

        specification_score = (
            get_specification_score({
                "specifications": product.specifications
            }) or 0
        )

        final_score = (
            price_score * 0.30
            + rating_score * 0.30
            + review_score * 0.25
            + specification_score * 0.15
        )

        results.append({
            "product": product,
            "price_score": round(price_score, 2),
            "rating_score": round(rating_score, 2),
            "review_score": round(review_score, 2),
            "specification_score": round(specification_score, 2),
            "final_score": round(final_score, 2),
            "review_warning": (
                "Very limited review evidence"
                if reviews < 20 else ""
            ),
            "price_warning": (
                "Price needs verification"
                if price is None or price <= 0 else ""
            ),
        })

    results.sort(
        key=lambda result: result["final_score"],
        reverse=True
    )

    return results


# =====================================================
# 13. CROSS-WEBSITE RECOMMENDATION
# =====================================================

def recommend_comparison_items(items):
    """
    Compare products using ten weighted factors.

    Price                 20%
    Seller trust          15%
    Product rating        10%
    Review evidence       10%
    Product condition     10%
    Cosmetic condition    10%
    Battery health        10%
    Return policy          5%
    Warranty               5%
    Specifications         5%

    Total                  100%

    Missing information is excluded from coverage.
    Used phones with unknown battery health receive
    a low battery score and a warning.

    eBay listings without confirmed shipping are not
    eligible for Best Overall.
    """

    if not items:
        return []

    weights = {
        "price": 20,
        "seller_trust": 15,
        "product_rating": 10,
        "review_evidence": 10,
        "condition": 10,
        "cosmetic_condition": 10,
        "battery_health": 10,
        "returns": 5,
        "warranty": 5,
        "specifications": 5,
    }

    # ---------------------------------------------
    # 1. PREPARE PRICE INFORMATION
    # ---------------------------------------------

    valid_prices = []

    for item in items:

        item["_warnings"] = []
        item["_excluded"] = False

        title = get_item_text(item)

        excluded_patterns = [
            r"\bfor parts\b",
            r"\bparts only\b",
            r"\bnot working\b",
            r"\bfaulty\b",
            r"\bdefective\b",
            r"\bspares or repair\b",
            r"\bspares and repairs\b",
            r"\bcracked screen\b",
            r"\bbroken screen\b",
            r"\bdoes not turn on\b",
        ]

        if any(re.search(pattern, title) for pattern in excluded_patterns):
            item["_excluded"] = True

        website = " ".join([
            str(item.get("website") or ""),
            str(item.get("website_name") or ""),
            str(item.get("source") or ""),
        ]).lower()

        is_ebay = "ebay" in website

        item["_is_ebay"] = is_ebay

        currency = (
            item.get("total_price_currency")
            or item.get("currency")
            or "CAD"
        )

        shipping_confirmed = False

        if is_ebay:

            if item.get("total_price") is not None:

                raw_price = item.get("total_price")
                currency = item.get("total_price_currency") or currency
                shipping_confirmed = bool(
                    item.get("shipping_included")
                )

            else:

                raw_price = item.get("price")

                shipping_confirmed = bool(
                    item.get("shipping_included")
                )

                if (
                    item.get("shipping_cost") is not None
                    and item.get("shipping_included")
                ):
                    amount, currency = read_money(
                        raw_price, currency
                    )

                    shipping, shipping_currency = read_money(
                        item.get("shipping_cost"), currency
                    )

                    if (
                        amount is not None
                        and shipping is not None
                        and currency == shipping_currency
                    ):
                        raw_price = amount + shipping
                    else:
                        shipping_confirmed = False

        else:

            raw_price = (
                item.get("total_price")
                if item.get("total_price") is not None
                else item.get("price")
            )

            shipping_confirmed = bool(
                item.get("shipping_included")
            )

        amount, currency = read_money(raw_price, currency)

        price_cad = (
            convert_to_cad(amount, currency)
            if amount is not None else None
        )

        if item["_excluded"]:
            price_cad = None

        item["comparison_price_cad"] = price_cad
        item["shipping_included"] = shipping_confirmed
        item["battery_health"] = get_battery_health(item)

        if is_ebay and not shipping_confirmed:
            item["_warnings"].append(
                "Shipping cost is not confirmed. "
                "The displayed price may exclude shipping."
            )

        if price_cad is not None:
            valid_prices.append(price_cad)

    # ---------------------------------------------
    # 2. PRICE BENCHMARK
    # ---------------------------------------------

    minimum_price = min(valid_prices) if valid_prices else None

    sorted_prices = sorted(valid_prices)

    if sorted_prices:
        middle = len(sorted_prices) // 2

        if len(sorted_prices) % 2 == 0:
            median_price = (
                sorted_prices[middle - 1] + sorted_prices[middle]
            ) / 2
        else:
            median_price = sorted_prices[middle]
    else:
        median_price = None

    maximum_reviews = max(
        [
            max(int(item.get("review_count") or 0), 0)
            for item in items
        ],
        default=0
    )

    # ---------------------------------------------
    # 3. SCORE EACH PRODUCT
    # ---------------------------------------------

    for item in items:

        scores = {}
        warnings = item["_warnings"]

        if item["_excluded"]:
            item["recommendation_excluded"] = True
            item["exclusion_reason"] = (
                "Listing indicates a damaged, defective, "
                "or parts-only product."
            )
            item["final_score"] = 0
            item["score_coverage"] = 0
            item["recommendation_eligible"] = False
            item["score_factors"] = {}
            item["listing_warning"] = item["exclusion_reason"]
            continue

        # PRICE
        price = item.get("comparison_price_cad")

        if price is not None and minimum_price is not None:

            price_score = min(
                100,
                minimum_price / price * 100
            )

            scores["price"] = price_score

        else:
            warnings.append("Price is unavailable or unsupported.")

        # SELLER TRUST
        seller_score = get_seller_trust_score(item)

        if seller_score is not None:
            scores["seller_trust"] = seller_score
        else:
            warnings.append("Seller reputation is unavailable.")

        # PRODUCT RATING
        rating_score = get_rating_score(item)

        if rating_score is not None:
            scores["product_rating"] = rating_score
        else:
            warnings.append("Product rating evidence is unavailable.")

        # REVIEW EVIDENCE
        review_score = get_review_score(item, maximum_reviews)

        if review_score is not None:
            scores["review_evidence"] = review_score
        else:
            warnings.append("Customer review count is unavailable.")

        # PRODUCT CONDITION
        condition_score = get_condition_score(item)

        if condition_score is not None:
            scores["condition"] = condition_score
        else:
            warnings.append("Product condition is not confirmed.")

        # COSMETIC CONDITION
        cosmetic_score = get_cosmetic_condition_score(item)

        if cosmetic_score is not None:
            scores["cosmetic_condition"] = cosmetic_score
        else:
            warnings.append(
                "Cosmetic condition is not clearly described."
            )

        # BATTERY HEALTH
        if is_phone_listing(item):

            battery = item.get("battery_health")

            if battery is not None:

                scores["battery_health"] = float(battery)

                if battery < 80:
                    warnings.append(
                        f"Battery health is low: {battery}%."
                    )

            elif "used" in str(item.get("condition") or "").lower():

                scores["battery_health"] = 20

                warnings.append(
                    "Used phone: battery health not provided. "
                    "Battery score reduced."
                )

            else:
                warnings.append(
                    "Battery health is not confirmed."
                )

        # RETURNS
        return_score = get_return_score(item)

        if return_score is not None:
            scores["returns"] = return_score
        else:
            warnings.append("Return policy is unavailable.")

        # WARRANTY
        warranty_score = get_warranty_score(item)

        if warranty_score is not None:
            scores["warranty"] = warranty_score
        else:
            warnings.append("Warranty coverage is not confirmed.")

        # SPECIFICATIONS
        specification_score = get_specification_score(item)

        if specification_score is not None:
            scores["specifications"] = specification_score
        else:
            warnings.append("Product specifications are unavailable.")

        # -----------------------------------------
        # 4. WEIGHTED FINAL SCORE
        # -----------------------------------------

        available_weight = sum(
            weights[factor]
            for factor in scores
        )

        if available_weight > 0:

            final_score = sum(
                weights[factor] * score
                for factor, score in scores.items()
            ) / available_weight

        else:
            final_score = 0

        # -----------------------------------------
        # 5. PRICE WARNING
        # -----------------------------------------

        suspicious_price = False

        if (
            price is not None
            and median_price is not None
            and median_price > 0
            and price < median_price * 0.50
        ):
            suspicious_price = True

            warnings.append(
                "Price is unusually low compared with other "
                "matching listings. Verify the item carefully."
            )

        # -----------------------------------------
        # 6. RECOMMENDATION ELIGIBILITY
        # -----------------------------------------

        coverage = available_weight

        shipping_verified = (
            not item["_is_ebay"]
            or item.get("shipping_included", False)
        )

        eligible = (
            coverage >= 70
            and shipping_verified
            and not suspicious_price
        )

        if not shipping_verified:
            warnings.append(
                "Not eligible for Best Overall until shipping "
                "cost is confirmed."
            )

        if suspicious_price:
            warnings.append(
                "Not eligible for Best Overall until unusually "
                "low price is verified."
            )

        if coverage < 70:
            warnings.append(
                f"Insufficient information coverage: {coverage}%."
            )

        # -----------------------------------------
        # 7. OUTPUT FIELDS
        # -----------------------------------------

        item["price_score"] = (
            round(scores["price"], 2)
            if "price" in scores else None
        )

        item["final_score"] = round(final_score, 2)
        item["score_coverage"] = coverage

        item["score_factors"] = {
            factor: round(score, 2)
            for factor, score in scores.items()
        }

        item["suspicious_price"] = suspicious_price

        item["recommendation_excluded"] = False
        item["exclusion_reason"] = ""

        item["recommendation_eligible"] = eligible

        item["display_total_price_cad"] = (
            round(price, 2)
            if price is not None else None
        )

        item["listing_warning"] = "; ".join(
            dict.fromkeys(warnings)
        )

        # Remove internal calculation fields.
        item.pop("_warnings", None)
        item.pop("_excluded", None)
        item.pop("_is_ebay", None)

    # ---------------------------------------------
    # 8. SORT RESULTS
    # ---------------------------------------------

    items.sort(
        key=lambda item: (
            item.get("recommendation_eligible", False),
            item.get("final_score", 0)
        ),
        reverse=True
    )

    return items
