"""
Tests for reports API endpoints.
"""
import pytest


class TestQuarterlyReportsEndpoint:
    """Test suite for GET /api/reports/quarterly."""

    def test_get_quarterly_reports_structure(self, client):
        """Test the quarterly reports response has the expected structure."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for quarter in data:
            assert "quarter" in quarter
            assert "total_orders" in quarter
            assert "total_revenue" in quarter
            assert "avg_order_value" in quarter
            assert "fulfillment_rate" in quarter
            assert isinstance(quarter["total_orders"], int)
            assert isinstance(quarter["total_revenue"], (int, float))

    def test_quarterly_reports_sorted_by_quarter(self, client):
        """Quarters should be returned in ascending order."""
        response = client.get("/api/reports/quarterly")
        data = response.json()

        quarters = [q["quarter"] for q in data]
        assert quarters == sorted(quarters)

    def test_quarterly_reports_warehouse_filter_narrows_results(self, client):
        """Filtering by warehouse should never increase total orders across quarters."""
        unfiltered = client.get("/api/reports/quarterly").json()
        filtered = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        unfiltered_total = sum(q["total_orders"] for q in unfiltered)
        filtered_total = sum(q["total_orders"] for q in filtered)
        assert filtered_total <= unfiltered_total

    def test_quarterly_reports_category_filter(self, client):
        """Filtering by a category should only count orders from that category."""
        response = client.get("/api/reports/quarterly?category=Sensors")
        assert response.status_code == 200

        # Cross-check against the raw filtered order set
        orders_response = client.get("/api/orders?category=Sensors")
        orders_data = orders_response.json()
        expected_total = sum(1 for o in orders_data if o.get("order_date"))

        data = response.json()
        actual_total = sum(q["total_orders"] for q in data)
        assert actual_total == expected_total

    def test_quarterly_reports_status_filter(self, client):
        """Filtering by status should only include matching orders."""
        response = client.get("/api/reports/quarterly?status=Delivered")
        data = response.json()

        for quarter in data:
            # All orders counted must be delivered, so fulfillment rate is 100%
            assert quarter["fulfillment_rate"] == 100.0

    def test_quarterly_reports_month_filter(self, client):
        """Filtering by a single month should only include that month's quarter."""
        response = client.get("/api/reports/quarterly?month=2025-01")
        data = response.json()

        quarters = [q["quarter"] for q in data]
        assert quarters == ["Q1-2025"]

    def test_quarterly_reports_nonexistent_filter_returns_empty(self, client):
        """A filter combination matching no orders returns an empty list."""
        response = client.get("/api/reports/quarterly?warehouse=Nonexistent Warehouse")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendsEndpoint:
    """Test suite for GET /api/reports/monthly-trends."""

    def test_get_monthly_trends_structure(self, client):
        """Test the monthly trends response has the expected structure."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for month in data:
            assert "month" in month
            assert "order_count" in month
            assert "revenue" in month
            assert "delivered_count" in month

    def test_monthly_trends_sorted_by_month(self, client):
        """Months should be returned in ascending order."""
        response = client.get("/api/reports/monthly-trends")
        data = response.json()

        months = [m["month"] for m in data]
        assert months == sorted(months)

    def test_monthly_trends_month_filter_returns_single_month(self, client):
        """Filtering by a specific month should return only that month."""
        response = client.get("/api/reports/monthly-trends?month=2025-03")
        data = response.json()

        assert len(data) == 1
        assert data[0]["month"] == "2025-03"

    def test_monthly_trends_warehouse_filter_narrows_results(self, client):
        """Filtering by warehouse should never increase total order count."""
        unfiltered = client.get("/api/reports/monthly-trends").json()
        filtered = client.get("/api/reports/monthly-trends?warehouse=London").json()

        unfiltered_total = sum(m["order_count"] for m in unfiltered)
        filtered_total = sum(m["order_count"] for m in filtered)
        assert filtered_total <= unfiltered_total

    def test_monthly_trends_multiple_filters_combine(self, client):
        """Multiple filters should combine (AND), matching /api/orders with the same filters."""
        response = client.get(
            "/api/reports/monthly-trends?warehouse=Tokyo&category=Sensors&status=Delivered"
        )
        data = response.json()

        orders_response = client.get(
            "/api/orders?warehouse=Tokyo&category=Sensors&status=Delivered"
        )
        orders_data = orders_response.json()

        expected_total = len(orders_data)
        actual_total = sum(m["order_count"] for m in data)
        assert actual_total == expected_total

    def test_monthly_trends_nonexistent_filter_returns_empty(self, client):
        """A filter combination matching no orders returns an empty list."""
        response = client.get("/api/reports/monthly-trends?category=Nonexistent Category")
        assert response.status_code == 200
        assert response.json() == []
