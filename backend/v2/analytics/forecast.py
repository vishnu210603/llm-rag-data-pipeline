import time
import numpy as np

from datetime import date, timedelta

from backend.v2.analytics.anomaly import anomaly_engine


class ForecastEngine:

    def predict(self, values, horizon, method):

        values = np.asarray(values, dtype=float)

        if method == "naive":

            return np.repeat(
                values[-1],
                horizon
            )

        if method == "moving_average":

            return np.repeat(
                np.mean(values[-28:]),
                horizon
            )

        if method == "seasonal_naive":

            return np.resize(
                values[-7:],
                horizon
            )

        if method == "linear_trend":

            x = np.arange(len(values))

            slope, intercept = np.polyfit(
                x,
                values,
                1
            )

            future = np.arange(
                len(values),
                len(values) + horizon
            )

            return slope * future + intercept

        raise ValueError("Unknown forecasting method")

    def constrain(self, values, metric):

        values = np.maximum(
            np.asarray(values, dtype=float),
            0
        )

        if metric == "cancellation_rate":
            values = np.minimum(values, 100)

        return values

    def execute(
        self,
        metric,
        city=None,
        horizon=14,
        days=180
    ):

        start = time.perf_counter()

        horizon = max(1, min(int(horizon), 30))

        series = anomaly_engine.get_series(
            metric,
            city,
            days
        )

        if len(series) < 60:

            return {
                "status": "no_evidence",
                "reason": "At least 60 observations required"
            }

        dates = [
            date.fromisoformat(row["date"])
            for row in series
        ]

        if any(
            (dates[i] - dates[i - 1]).days != 1
            for i in range(1, len(dates))
        ):

            return {
                "status": "no_evidence",
                "reason": "Daily time series contains missing dates"
            }

        values = np.array([
            row["value"]
            for row in series
        ], dtype=float)

        methods = [
            "naive",
            "moving_average",
            "seasonal_naive",
            "linear_trend"
        ]

        # Use historical rolling-origin evaluation.
        # Future observations are excluded from training.

        validation_horizon = min(horizon, 14)

        origins = list(range(
            max(35, len(values) - 42),
            len(values) - validation_horizon + 1,
            7
        ))

        if not origins:

            return {
                "status": "no_evidence",
                "reason": "Insufficient backtesting observations"
            }

        scores = []
        errors_by_method = {}

        for method in methods:

            errors = []
            actuals = []

            for origin in origins:

                train = values[:origin]

                actual = values[
                    origin:origin + validation_horizon
                ]

                predicted = self.predict(
                    train,
                    len(actual),
                    method
                )

                predicted = self.constrain(
                    predicted,
                    metric
                )

                errors.extend(
                    actual - predicted
                )

                actuals.extend(actual)

            errors = np.asarray(errors)

            mae = float(
                np.mean(np.abs(errors))
            )

            rmse = float(
                np.sqrt(np.mean(errors ** 2))
            )

            denominator = np.sum(
                np.abs(actuals)
            )

            wape = (
                float(
                    100 * np.sum(np.abs(errors))
                    / denominator
                )
                if denominator > 0 else None
            )

            scores.append({
                "method": method,
                "mae": mae,
                "rmse": rmse,
                "wape_pct": wape
            })

            errors_by_method[method] = errors

        scores.sort(
            key=lambda row: row["mae"]
        )

        selected = scores[0]["method"]

        predicted = self.constrain(
            self.predict(
                values,
                horizon,
                selected
            ),
            metric
        )

        residuals = errors_by_method[selected]

        lower_error = float(
            np.quantile(residuals, 0.05)
        )

        upper_error = float(
            np.quantile(residuals, 0.95)
        )

        lower = self.constrain(
            predicted + min(lower_error, 0),
            metric
        )

        upper = self.constrain(
            predicted + max(upper_error, 0),
            metric
        )

        last_date = dates[-1]

        forecast = []

        for index in range(horizon):

            forecast.append({
                "date": (
                    last_date + timedelta(days=index + 1)
                ).isoformat(),
                "predicted": float(predicted[index]),
                "lower_estimate": float(lower[index]),
                "upper_estimate": float(upper[index])
            })

        return {
            "status": "success",
            "metric": metric,
            "city": city or "All cities",
            "unit": anomaly_engine.METRICS[metric]["unit"],
            "selected_model": selected,
            "training_observations": len(values),
            "training_end": last_date.isoformat(),
            "forecast_horizon": horizon,
            "backtest_folds": len(origins),
            "backtest_horizon": validation_horizon,
            "model_comparison": scores,
            "forecast": forecast,
            "historical_series": series[-60:],
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Forecast starts after the historical dataset ends.",
                "This is not a forecast from today's date.",
                "Model selection uses rolling historical backtests.",
                "Reported backtest errors are not independent test errors.",
                "Uncertainty ranges are empirical residual estimates.",
                "Ranges do not guarantee future coverage.",
                "External events and structural changes are not modelled."
            ]
        }


forecast_engine = ForecastEngine()