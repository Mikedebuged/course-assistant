# Two roles: one for AWS to start the container, one for the app inside it

data "aws_iam_policy_document" "ecs_tasks" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

# Start-up role: pull the image and write logs
resource "aws_iam_role" "startup" {
  name               = "acolyte-startup"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks.json
}

resource "aws_iam_role_policy_attachment" "startup" {
  role       = aws_iam_role.startup.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# App role: read the index and call the two models, nothing else
resource "aws_iam_role" "app" {
  name               = "acolyte-app"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks.json
}

data "aws_iam_policy_document" "app" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.index.arn}/index/*"]
  }

  # Nova Lite's Canada route can answer from either Canadian Region
  statement {
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:aws:bedrock:ca-central-1::foundation-model/amazon.titan-embed-text-v2:0",
      "arn:aws:bedrock:ca-central-1:${local.account}:inference-profile/ca.amazon.nova-lite-v1:0",
      "arn:aws:bedrock:ca-central-1::foundation-model/amazon.nova-lite-v1:0",
      "arn:aws:bedrock:ca-west-1::foundation-model/amazon.nova-lite-v1:0",
      "arn:aws:bedrock:ca-central-1::foundation-model/amazon.rerank-v1:0",
    ]
  }

  # AWS checks this as well as InvokeModel, and it can't be tied to one model
  statement {
    actions   = ["bedrock:Rerank"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "app" {
  name   = "read-index-and-call-models"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.app.json
}