# from datetime import datetime
# from airflow import DAG
# from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
# from airflow.providers.standard.operators.bash import BashOperator


# DBT = "/opt/airflow/dbt_venv/bin/dbt"
# DBT_PROJECT = "/opt/airflow/dbt/zomato"

# COPY_RAW=[
#     "USE WAREHOUSE ZOMATO_WH",
#     "COPY INTO ZOMATO.RAW.restaurants FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/restaurants/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.reviews FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/reviews/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.users FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/users/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.food FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/food/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.orders FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/orders/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.menu FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/menu/  ON_ERROR = 'CONTINUE'",
#     "COPY INTO ZOMATO.RAW.order_items FROM @ZOMATO.RAW.ZOMATO_RAW_STAGE/order_items/  ON_ERROR = 'CONTINUE'",
# ]


# with DAG(
#     dag_id="zomato_batch",
#     start_date=datetime(2024, 6, 1),
#     schedule="@daily",
#     catchup=False,
#     tags=["zomato", "batch", "dbt"],
#     doc_md="doc"
# ) as dag:

#     reload_raw = SQLExecuteQueryOperator(
#         task_id="reload_raw",
#         conn_id="snowflake_default",
#         sql=COPY_RAW,
#         split_statements=True,
#         autocommit=True,
#     )

#     dbt_build_code = BashOperator(
#         task_id="dbt_build_code",
#         bash_command=f"{DBT} build --project-dir {DBT_PROJECT} --profiles-dir {DBT_PROJECT}"
#     )

#     reload_raw >> dbt_build_code



from datetime import datetime

from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.providers.standard.operators.bash import BashOperator


# --------------------------------------------------
# Configuration
# --------------------------------------------------

DBT = "/opt/airflow/dbt_venv/bin/dbt"
DBT_PROJECT = "/opt/airflow/dbt/zomato"

SNOWFLAKE_DATABASE = "ZOMATO"
SNOWFLAKE_SCHEMA = "RAW"
SNOWFLAKE_STAGE = "ZOMATO_LOCAL_STAGE"
SNOWFLAKE_WAREHOUSE = "ZOMATO_WH"


# --------------------------------------------------
# Raw Data Loading Queries
# --------------------------------------------------

COPY_RAW = [
    f"USE WAREHOUSE {SNOWFLAKE_WAREHOUSE}",

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.restaurants
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/restaurants/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.reviews
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/reviews/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.users
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/users/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.food
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/food/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.orders
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/orders/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.menu
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/menu/
    ON_ERROR = 'CONTINUE'
    """,

    f"""
    COPY INTO {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.order_items
    FROM @{SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{SNOWFLAKE_STAGE}/order_items/
    ON_ERROR = 'CONTINUE'
    """,
]


# --------------------------------------------------
# DAG Definition
# --------------------------------------------------

with DAG(
    dag_id="zomato_batch",
    start_date=datetime(2024, 6, 1),
    schedule="@daily",
    catchup=False,
    tags=["zomato", "batch", "dbt"],
    description="Load Zomato raw data into Snowflake and execute dbt transformations.",
) as dag:

    # Task 1: Load raw data into Snowflake
    reload_raw = SQLExecuteQueryOperator(
        task_id="reload_raw",
        conn_id="snowflake_default",
        sql=COPY_RAW,
        autocommit=True,
        doc="Load raw Zomato datasets from the Snowflake internal stage.",
    )

    # Task 2: Execute dbt transformations
    dbt_build_code = BashOperator(
        task_id="dbt_build_code",
        bash_command=(
            "set -euo pipefail\n"
            f"{DBT} build "
            f"--project-dir {DBT_PROJECT} "
            f"--profiles-dir {DBT_PROJECT}"
        ),
        doc="Build and test dbt models after successful raw data loading.",
    )


    # enrich_reviews = BashOperator(
    #     task_id="enrich_reviews",
    #     bash_command= "python/opt/airflow/ai/enrich_reviews.py",
    # )

    enrich_reviews = BashOperator(
    task_id="enrich_reviews",
    bash_command=(
        "set -euo pipefail\n"
        "python /opt/airflow/ai/enrich_reviews.py"
    ),
    cwd="/opt/airflow/ai",
)



    dbt_build_ai = BashOperator(
        task_id="dbt_build_ai",
        bash_command=f"{DBT} build --select tag:ai --project-dir {DBT_PROJECT} --profiles-dir {DBT_PROJECT}",
    )


    # --------------------------------------------------
    # Task Dependencies
    # --------------------------------------------------

    reload_raw >> dbt_build_code >> enrich_reviews >> dbt_build_ai
