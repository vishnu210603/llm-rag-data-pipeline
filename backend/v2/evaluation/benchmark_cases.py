"""Fixed snapshot benchmark, based on independently executed reference queries."""
CASES = [
    ('orders', 'What is the total number of historical orders?', ['total_orders'], [(10000000,)]),
    ('revenue', 'What is the total historical delivered revenue? Alias the result revenue.', ['revenue'], [(4418169887,)]),
    ('aov', 'What is the historical average order value for delivered orders? Alias it aov.', ['aov'], [(482.8536588911055,)]),
    ('cancellation', 'What is the exact historical cancellation rate percentage calculated from individual orders? Alias it cancellation_rate_pct.', ['cancellation_rate_pct'], [(5.99251,)]),
    ('delivery', 'What is the average delivery time in minutes for delivered orders? Alias it avg_delivery_minutes.', ['avg_delivery_minutes'], [(31.074366549429612,)]),
    ('top_cities', 'Return the top three cities by historical delivered revenue, with columns city and revenue.', ['city','revenue'], [('Bangalore',536698846),('Delhi',407092721),('Chennai',355572437)]),
    ('city_revenue', 'Compare Mumbai and Pune by historical delivered revenue, with columns city and revenue.', ['city','revenue'], [('Mumbai',215960735),('Pune',335136637)]),
    ('city_cancellation', 'Calculate exact order-level historical cancellation percentages for Mumbai and Pune, with columns city and cancellation_rate_pct.', ['city','cancellation_rate_pct'], [('Mumbai',5.934311662909514),('Pune',5.970820466556374)]),
    ('demographics', 'Return customer counts by age segment, with columns age_segment and total_customers.', ['age_segment','total_customers'], [('Gen Z',55934),('Millennial',44066)]),
    ('cuisines', 'Return top five stored cuisine combinations by delivered revenue, without splitting combinations. Columns cuisine and revenue.', ['cuisine','revenue'], [('North Indian,Chinese',223065955),('Indian,Chinese',138920198),('Indian',134085562),('North Indian',122943112),('Chinese',110661490)]),
]
