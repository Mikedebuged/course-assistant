# A CloudWatch dashboard built from the JSON lines the app logs

locals {
  # Title, chart type and query for each box. The prices are Nova Lite's in
  # Canada (Central) on Dec 23, 2026: $0.064 and $0.256 per million tokens
  charts = [
    {
      title = "Response time in ms: median and 95th percentile"
      view  = "timeSeries"
      query = "filter event = 'ask' | stats pct(total_ms, 50) as median, pct(total_ms, 95) as p95 by bin(5m)"
    },
    {
      title = "Where the time goes in ms: search and answer"
      view  = "timeSeries"
      query = "filter event = 'ask' | stats avg(search_ms) as search, avg(answer_ms) as answer by bin(5m)"
    },
    {
      title = "Questions, tokens and model cost per 1,000 questions (US$)"
      view  = "table"
      query = "filter event = 'model' | fields input_tokens * 0.000064 + output_tokens * 0.000256 as cost | stats count(*) as questions, avg(input_tokens) as input, avg(output_tokens) as output, avg(cost) as dollars_per_1000"
    },
    {
      title = "Failed calls to AWS"
      view  = "table"
      query = "filter event = 'error' | stats count(*) as failures by kind"
    },
  ]
}

resource "aws_cloudwatch_dashboard" "app" {
  dashboard_name = "acolyte"
  dashboard_body = jsonencode({
    widgets = [for i, chart in local.charts : {
      type   = "log"
      x      = (i % 2) * 12
      y      = floor(i / 2) * 6
      width  = 12
      height = 6
      properties = {
        title  = chart.title
        view   = chart.view
        region = "ca-central-1"
        query  = "SOURCE '${aws_cloudwatch_log_group.app.name}' | ${chart.query}"
      }
    }]
  })
}