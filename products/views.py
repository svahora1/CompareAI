from django.shortcuts import render
from .matching import match_products
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
# Create your views here.
from django.shortcuts import render
from django.shortcuts import render
from .models import Product
from .recommendation import recommend_products
from .matching import match_products


def home(request):
    return render(request, "products/home.html")


from django.shortcuts import render
from django.db.models import Q
from .models import Product


def product_search(request):
    search_query = request.GET.get("q", "").strip()

    # Search existing products in Django database
    products = Product.objects.all()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(category__icontains=search_query)
        )

    # Search live products from eBay Canada
    ebay_products = []
    ebay_error = False

    if search_query:
        try:
            from products.services.ebay import search_ebay_products
            ebay_products = search_ebay_products(search_query)

        except Exception as e:
            print("eBay search error:", e)
            ebay_error = True

    context = {
        "products": products,
        "ebay_products": ebay_products,
        "ebay_error": ebay_error,
        "search_query": search_query,
    }

    return render(request, "products/search.html", context)


# NEW ONE 



from django.shortcuts import render, redirect
from .models import Product







def compare_products(request):
    from .models import Product
    from .recommendation import recommend_comparison_items
    from .services.ebay import get_ebay_item
    from .matching import calculate_similarity

    search_query = request.GET.get("q", "").strip()

    product_ids = request.GET.getlist("products")
    ebay_item_ids = request.GET.getlist("ebay_items")

    comparison_items = []
    errors = []

    if not search_query:
        return render(request, "products/compare.html", {
            "recommendations": [],
            "best_product": None,
            "errors": [
                "Original product search is missing. Please search again."
            ],
            "recommendation_reasons": [],
            "best_incomplete_product": None,
        })

    MIN_SIMILARITY = 50

    # =====================================================
    # 1. DATABASE PRODUCTS
    # =====================================================

    selected_products = Product.objects.filter(id__in=product_ids)

    for product in selected_products:

        similarity = calculate_similarity(
            search_query,
            product.name
        )

        if similarity < MIN_SIMILARITY:
            print(
                "REJECTED DATABASE PRODUCT:",
                product.name,
                "Similarity:",
                similarity
            )
            continue

        comparison_items.append({
            "source": "Database",
            "name": product.name,
            "website": product.website_name,

            "price": (
                float(product.price)
                if product.price is not None else None
            ),

            "currency": (product.currency or "CAD").upper(),

            "price_usd": (
                float(product.price)
                if product.price is not None
                and (product.currency or "").upper() == "USD"
                else None
            ),

            "rating": (
                float(product.rating)
                if product.rating is not None else None
            ),

            "review_count": product.review_count,

            # Seller information unavailable.
            "seller_feedback_percentage": None,
            "seller_feedback_count": None,
            "seller_feedback_score": None,

            "condition": (
                getattr(product, "condition", None) or "Unknown"
            ),

            "shipping": "Not available",
            "shipping_included": False,
            "shipping_cost": None,

            "returns_accepted": None,
            "return_period": None,
            "return_shipping_cost_payer": None,

            "description": product.description or "",
            "specifications": product.specifications or {},
            "url": product.product_url,
        })

    # =====================================================
    # 2. LIVE EBAY PRODUCTS
    # =====================================================

    for ebay_item_id in ebay_item_ids:

        try:
            details = get_ebay_item(ebay_item_id)

            if not isinstance(details, dict) or not details:
                errors.append(
                    f"Could not retrieve details for eBay item {ebay_item_id}"
                )
                continue

            product_name = details.get(
                "title",
                "Unknown product"
            )

            similarity = calculate_similarity(
                search_query,
                product_name
            )

            if similarity < MIN_SIMILARITY:
                print(
                    "REJECTED EBAY PRODUCT:",
                    product_name,
                    "Similarity:",
                    similarity
                )
                continue

            # ---------------------------------------------
            # PRICE AND CURRENCY
            # ---------------------------------------------

            price_data = details.get("price") or {}

            original_price = price_data.get("value")

            currency = (
                price_data.get("currency") or ""
            ).upper()

            try:
                price = (
                    float(original_price)
                    if original_price is not None else None
                )
            except (TypeError, ValueError):
                price = None

            price_usd = None

            if currency == "USD" and price is not None:

                price_usd = price

            elif (
                (price_data.get("convertedFromCurrency") or "").upper()
                == "USD"
                and price_data.get("convertedFromValue") is not None
            ):

                try:
                    price_usd = float(
                        price_data["convertedFromValue"]
                    )
                except (TypeError, ValueError):
                    price_usd = None

            # ---------------------------------------------
            # SELLER INFORMATION
            # ---------------------------------------------

            seller = details.get("seller") or {}

            seller_feedback_percentage = None
            seller_feedback_score = None

            try:
                if seller.get("feedbackPercentage") is not None:
                    seller_feedback_percentage = float(
                        seller["feedbackPercentage"]
                    )
            except (TypeError, ValueError):
                pass

            try:
                if seller.get("feedbackScore") is not None:
                    seller_feedback_score = int(
                        seller["feedbackScore"]
                    )
            except (TypeError, ValueError):
                pass

            seller_feedback_count = seller_feedback_score

            # ---------------------------------------------
            # SHIPPING INFORMATION
            # ---------------------------------------------

            shipping_options = (
                details.get("shippingOptions") or []
            )

            known_shipping = []

            for option in shipping_options:

                shipping_data = (
                    option.get("shippingCost") or {}
                )

                shipping_currency = (
                    shipping_data.get("currency") or ""
                ).upper()

                try:
                    shipping_value = float(
                        shipping_data.get("value")
                    )

                    if (
                        shipping_data.get("value") is not None
                        and shipping_currency == currency
                        and shipping_value >= 0
                    ):
                        known_shipping.append(shipping_value)

                except (TypeError, ValueError):
                    continue

            shipping_cost = (
                min(known_shipping)
                if known_shipping else None
            )

            shipping_included = (
                shipping_cost is not None
            )

            total_price = None
            total_price_usd = None

            if price is not None and shipping_cost is not None:

                total_price = price + shipping_cost

                if currency == "USD":
                    total_price_usd = total_price

                elif price_usd is not None and price > 0:
                    total_price_usd = (
                        total_price * (price_usd / price)
                    )

            # ---------------------------------------------
            # PRODUCT SPECIFICATIONS
            # ---------------------------------------------

            specifications = {
                aspect.get("name"): aspect.get("value")
                for aspect in (
                    details.get("localizedAspects") or []
                )
                if aspect.get("name") and aspect.get("value")
            }

            # ---------------------------------------------
            # PRODUCT RATINGS AND REVIEWS
            # ---------------------------------------------

            rating_data = details.get(
                "primaryProductReviewRating"
            )

            rating = None
            review_count = None

            if isinstance(rating_data, dict):

                raw_rating = rating_data.get("averageRating")
                raw_review_count = rating_data.get("reviewCount")

                try:
                    if raw_rating is not None:

                        rating = float(raw_rating)

                        if not 0 <= rating <= 5:
                            rating = None

                except (TypeError, ValueError):
                    rating = None

                try:
                    if raw_review_count is not None:

                        review_count = int(raw_review_count)

                        if review_count < 0:
                            review_count = None

                except (TypeError, ValueError):
                    review_count = None

            # ---------------------------------------------
            # RETURN POLICY
            # ---------------------------------------------

            return_terms = (
                details.get("returnTerms") or {}
            )

            return_period = return_terms.get("returnPeriod")

            returns_accepted = return_terms.get(
                "returnsAccepted"
            )

            return_shipping_cost_payer = return_terms.get(
                "returnShippingCostPayer"
            )

            # ---------------------------------------------
            # DESCRIPTION AND CONDITION DESCRIPTION
            # ---------------------------------------------

            description = details.get("description") or ""

            condition_description = (
                details.get("conditionDescription") or ""
            )

            # ---------------------------------------------
            # ADD EBAY PRODUCT
            # ---------------------------------------------

            comparison_items.append({

                "source": "eBay Canada",
                "name": product_name,
                "website": "eBay Canada",

                "price": price,
                "currency": currency,
                "price_usd": price_usd,

                "shipping_cost": shipping_cost,

                "shipping_currency": (
                    currency if shipping_cost is not None else None
                ),

                "shipping": (
                    f"{currency} {shipping_cost:.2f}"
                    if shipping_cost is not None
                    else "Not available"
                ),

                "shipping_included": shipping_included,

                "total_price": total_price,

                "total_price_currency": (
                    currency if total_price is not None else None
                ),

                "total_price_usd": total_price_usd,

                "rating": rating,
                "review_count": review_count,

                "seller_feedback_percentage": (
                    seller_feedback_percentage
                ),

                "seller_feedback_count": (
                    seller_feedback_count
                ),

                "seller_feedback_score": (
                    seller_feedback_score
                ),

                "condition": details.get("condition"),

                "conditionDescription": condition_description,

                "returns_accepted": returns_accepted,
                "return_period": return_period,

                "return_shipping_cost_payer": (
                    return_shipping_cost_payer
                ),

                "description": description,
                "specifications": specifications,

                "url": details.get("itemWebUrl"),
            })

        except Exception as e:

            print(
                "eBay item retrieval error:",
                ebay_item_id,
                e
            )

            errors.append(
                f"Could not retrieve eBay item {ebay_item_id}: {e}"
            )

    # =====================================================
    # 3. CALCULATE RECOMMENDATIONS
    # =====================================================

    recommendations = recommend_comparison_items(
        comparison_items
    )

    for item in recommendations:

        print(
            "DEBUG:",
            item.get("name"),
            "Final:", item.get("final_score"),
            "Coverage:", item.get("score_coverage"),
            "Eligible:", item.get("recommendation_eligible"),
            "Battery:", item.get("battery_health"),
            "Seller trust:", item.get("seller_feedback_percentage"),
            "Shipping included:", item.get("shipping_included"),
        )

    # =====================================================
    # 4. SELECT BEST ELIGIBLE PRODUCT
    # =====================================================

    best_product = next(
        (
            item for item in recommendations
            if item.get("recommendation_eligible")
        ),
        None
    )

    # =====================================================
    # 5. SELECT BEST INCOMPLETE PRODUCT
    # =====================================================

    best_incomplete_product = max(
        (
            item for item in recommendations
            if not item.get("recommendation_eligible")
            and item.get("final_score") is not None
        ),
        key=lambda item: item.get("final_score", 0),
        default=None
    )

    # =====================================================
    # 6. RECOMMENDATION EXPLANATION
    # =====================================================

    recommendation_reasons = []

    if best_product:

        recommendation_reasons = [
            (
                f"This product qualified with "
                f"{best_product.get('score_coverage', 0)}% "
                f"score coverage."
            ),
            (
                "It achieved the highest final score "
                "among eligible matching products."
            ),
            (
                "Products below 70% coverage are not "
                "eligible for Best Overall."
            ),
        ]

    elif recommendations:

        recommendation_reasons = [
            (
                "No product currently meets all Best Overall "
                "eligibility requirements."
            ),
            (
                "Review missing shipping, seller, condition "
                "and product information before purchasing."
            ),
        ]

    # =====================================================
    # 7. RENDER COMPARISON PAGE
    # =====================================================

    return render(
        request,
        "products/compare.html",
        {
            "recommendations": recommendations,
            "best_product": best_product,
            "errors": errors,
            "recommendation_reasons": recommendation_reasons,
            "best_incomplete_product": best_incomplete_product,
        }
    )



# import product

def import_product(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        brand = request.POST.get("brand", "").strip()
        category = request.POST.get("category", "").strip()
        website_name = request.POST.get("website_name", "").strip()
        product_url = request.POST.get("product_url", "").strip()
        currency = request.POST.get("currency", "CAD").strip().upper()
        price_text = request.POST.get("price", "").strip()

        if not all([name, website_name, product_url]):
            return render(
                request,
                "products/import.html",
                {"error": "Name, website name, and product URL are required."},
            )

        try:
            URLValidator(schemes=["http", "https"])(product_url)
        except ValidationError:
            return render(
                request,
                "products/import.html",
                {"error": "Enter a valid HTTP or HTTPS product URL."},
            )

        if len(currency) > 10 or not currency:
            return render(
                request,
                "products/import.html",
                {"error": "Enter a valid currency code."},
            )

        try:
            price = Decimal(price_text) if price_text else None
            if price is not None and (
                not price.is_finite()
                or price < 0
                or price > Decimal("99999999.99")
            ):
                raise InvalidOperation
        except InvalidOperation:
            return render(
                request,
                "products/import.html",
                {"error": "Enter a valid non-negative price."},
            )

        Product.objects.create(
            name=name,
            brand=brand,
            category=category,
            website_name=website_name,
            product_url=product_url,
            price=price,
            currency=currency,
        )

        return redirect("product_search")

    return render(request, "products/import.html")



#matching product

def find_similar_products(request):

    from .matching import match_products, match_ebay_products
    from .services.ebay import search_ebay_products

    # Accept either q or search as the URL parameter
    search = request.GET.get("q", "").strip()

    if not search:
        search = request.GET.get("search", "").strip()

    results = []
    ebay_results = []
    ebay_error = False

    if search:

        # Match products from Django database
        results = match_products(search)

        # Search and match live eBay listings
        try:
            ebay_products = search_ebay_products(search)

            ebay_results = match_ebay_products(
                search,
                ebay_products
            )

        except Exception as e:
            print("eBay comparison error:", e)
            ebay_error = True

    return render(request, "products/matching.html", {
        "search": search,
        "results": results,
        "ebay_results": ebay_results,
        "ebay_error": ebay_error,
    })

