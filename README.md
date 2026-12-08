\# CompareAI – Product Comparison and Recommendation System



\## 1. Project Overview



CompareAI is a Django-based product comparison and recommendation system designed to help users evaluate products using multiple criteria rather than price alone.



The system retrieves product information from its local database and eBay Canada through the eBay Browse API. It compares matching products using factors such as price, product ratings, seller trust, condition, battery health, return policies, warranty information, and specifications.



CompareAI uses a \*\*rule-based multi-criteria decision-making approach\*\* to calculate product scores and identify suitable recommendations. The recommendation score is not a probability; it represents a weighted evaluation of the available product evidence.



\## 2. Main Objectives



\- Retrieve product information from multiple available sources.

\- Identify relevant products using product names, brands, and model information.

\- Filter unrelated products, accessories, and parts-only listings.

\- Compare products using multiple evaluation criteria.

\- Consider product condition, seller reliability, and customer feedback.

\- Convert USD prices into CAD for easier comparison.

\- Display recommendation scores and evidence coverage.

\- Help users make more informed purchasing decisions.



\## 3. Key Features



\### Product Search and Retrieval

\- Search products using keywords.

\- Retrieve products from the local Django database.

\- Search eBay Canada using the eBay Browse API.



\### Product Matching

\- Normalize and compare product titles.

\- Validate product models and variants.

\- Distinguish related models, such as Samsung Galaxy S24, S24+, S24 FE, and S24 Ultra.

\- Filter accessories, replacement parts, and unrelated listings.

\- Reduce duplicate and irrelevant search results.



\### Multi-Criteria Recommendation



CompareAI evaluates products using the following weighted criteria:



| Evaluation factor | Weight |

|---|---:|

| Price | 20% |

| Seller trust | 15% |

| Product rating | 10% |

| Review evidence | 10% |

| Condition | 10% |

| Cosmetic condition | 10% |

| Battery health | 10% |

| Returns | 5% |

| Warranty | 5% |

| Specifications | 5% |

| \*\*Total\*\* | \*\*100%\*\* |



The system calculates a weighted score using the criteria for which usable evidence is available.



Missing information reduces evidence coverage. A product must achieve at least \*\*70% evidence coverage\*\* to qualify for the Best Overall recommendation.



\### Additional Evaluation Rules

\- Seller feedback and product ratings are evaluated separately.

\- Unconfirmed shipping information is treated cautiously.

\- Suspiciously low prices can trigger warnings.

\- Unknown battery health is not assumed to be healthy.

\- Damaged and parts-only listings are filtered.

\- Product condition and return information influence recommendations.



\### Currency Conversion

USD prices can be converted into CAD using the Frankfurter exchange-rate API. The retrieved rate is cached for six hours.



\## 4. Technologies Used



| Technology | Purpose |

|---|---|

| Python | Main programming language |

| Django | Backend web framework |

| SQLite | Development database |

| HTML | Web page structure |

| CSS | User interface styling |

| Bootstrap 5 | Responsive frontend design |

| JavaScript | Frontend interactions |

| eBay Browse API | External product retrieval |

| Requests | HTTP API communication |

| python-dotenv | Environment variable management |

| Frankfurter API | Currency conversion |



\## 5. Project Structure



```text

AIProductCompare/

│

├── config/

│   ├── \_\_init\_\_.py

│   ├── settings.py

│   ├── urls.py

│   ├── asgi.py

│   └── wsgi.py

│

├── products/

│   ├── migrations/

│   ├── services/

│   │   ├── \_\_init\_\_.py

│   │   └── ebay.py

│   ├── templates/

│   │   └── products/

│   ├── matching.py

│   ├── recommendation.py

│   ├── models.py

│   ├── views.py

│   ├── urls.py

│   ├── admin.py

│   └── tests.py

│

├── manage.py

├── requirements.txt

└── README.md

```



\## 6. Installation and Setup



\### Requirements



\- Python 3.13 or a compatible Python version

\- Git

\- Internet connection for external API functionality

\- eBay Developer account and Browse API credentials for live eBay searches



\### Step 1: Clone the repository



```bash

git clone https://github.com/svahora1/CompareAI.git

```



\### Step 2: Open the project directory



```bash

cd CompareAI

```



\### Step 3: Create a virtual environment



```bash

python -m venv venv

```



\### Step 4: Activate the virtual environment on Windows



```bash

venv\\Scripts\\activate

```



\### Step 5: Install dependencies



```bash

pip install -r requirements.txt

```



\### Step 6: Configure environment variables



Create a local `.env` file in the project root and add the eBay API credentials using the variable names expected by `products/services/ebay.py`.



\*\*Important:\*\* Never upload your `.env` file or API credentials to GitHub.



\### Step 7: Apply database migrations



```bash

python manage.py migrate

```



\### Step 8: Start the Django development server



```bash

python manage.py runserver

```



\### Step 9: Open the application



Visit:



http://127.0.0.1:8000/



\## 7. Recommendation Methodology



CompareAI applies a weighted scoring approach to evaluate products.



The recommendation score is calculated using the available evaluation criteria:



\\\[

Score =

\\frac{\\sum\_{i \\in A} w\_i s\_i}

{\\sum\_{i \\in A} w\_i}

\\]



Where:



\- \\(A\\) represents the evaluation criteria with usable evidence.

\- \\(w\_i\\) represents the weight assigned to each criterion.

\- \\(s\_i\\) represents the normalized score for that criterion.



Evidence coverage represents the total weight of criteria for which usable evidence is available.



The system uses this coverage to distinguish between products with sufficient evidence and products with incomplete information.



\## 8. Testing and Evaluation



The system was tested using product searches involving smartphones, including Apple iPhone and Samsung Galaxy models.



Testing focused on:



\- Product title and model matching.

\- Product variant validation.

\- Accessory and parts-only listing filtering.

\- Price and shipping comparisons.

\- Seller feedback evaluation.

\- Product rating and review evidence.

\- Condition and battery health warnings.

\- Recommendation score and evidence coverage.



One Samsung Galaxy S24 comparison produced an eligible recommendation with a score of 81.23/100 and 95% evidence coverage.



This example demonstrates how CompareAI considers multiple product attributes rather than selecting a product based only on its listed price.



\## 9. Limitations



\- Product availability and listing information depend on external API responses.

\- Not every listing provides complete product specifications.

\- Shipping, warranty, return, and battery information may be unavailable.

\- Product ratings and seller feedback represent different types of evidence.

\- Currency conversion depends on the availability of the external exchange-rate service.

\- Recommendation results depend on the quality and completeness of retrieved information.

\- The current implementation uses rule-based scoring rather than a trained machine-learning prediction model.



\## 10. Future Enhancements



\- Integrate additional product marketplaces.

\- Improve product matching for more product categories.

\- Expand product specification extraction.

\- Improve review and seller evidence analysis.

\- Add more extensive automated testing.

\- Enhance recommendation explanations and user interface design.



\## 11. Author and Repository



\*\*Project:\*\* CompareAI – Product Comparison and Recommendation System



\*\*GitHub Repository:\*\*  

https://github.com/svahora1/CompareAI



\*\*Repository Owner:\*\* svahora1



\---



\*CompareAI is an academic software project demonstrating product retrieval, product matching, and rule-based multi-criteria product recommendation.\*

