# The index bucket, the image store, and the service that runs the app

resource "aws_s3_bucket" "index" {
  bucket        = "acolyte-index-${local.account}"
  force_destroy = true # the Mac keeps the original, so a teardown may empty it
}

# Course materials: block every kind of public access
resource "aws_s3_bucket_public_access_block" "index" {
  bucket                  = aws_s3_bucket.index.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_ecr_repository" "app" {
  name         = "acolyte"
  force_delete = true
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/acolyte/app"
  retention_in_days = 14
}

resource "aws_ecs_cluster" "main" {
  name = "acolyte"
}

resource "aws_ecs_task_definition" "app" {
  family                   = "acolyte"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256 # a quarter of a processor
  memory                   = 512 # MB
  execution_role_arn       = aws_iam_role.startup.arn
  task_role_arn            = aws_iam_role.app.arn

  # Your Mac builds ARM images, so run on ARM machines
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }

  container_definitions = jsonencode([{
    name         = "app"
    image        = "${aws_ecr_repository.app.repository_url}:latest"
    essential    = true
    portMappings = [{ containerPort = 8000, protocol = "tcp" }]
    environment = [
      { name = "INDEX_BUCKET", value = aws_s3_bucket.index.bucket },
      { name = "HYBRID", value = var.hybrid },
      { name = "RERANK", value = var.rerank },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = "ca-central-1"
        awslogs-stream-prefix = "app"
      }
    }
  }])
}

resource "aws_ecs_service" "app" {
  name            = "acolyte"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = var.running
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.public.id]
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = true
  }

  # Permissions and the route to the internet must exist before the app starts
  depends_on = [
    aws_iam_role_policy.app,
    aws_iam_role_policy_attachment.startup,
    aws_route_table_association.public,
  ]
}

output "bucket" {
  value = aws_s3_bucket.index.bucket
}

output "image_repository" {
  value = aws_ecr_repository.app.repository_url
}