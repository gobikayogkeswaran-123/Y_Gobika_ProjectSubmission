##############################################
# IAM ROLE FOR BEDROCK KNOWLEDGE BASE
##############################################

resource "aws_iam_role" "bedrock_kb_role" {
  name = "${var.knowledge_base_name}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "bedrock.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "bedrock_kb_policy" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonBedrockFullAccess"
  role       = aws_iam_role.bedrock_kb_role.name
}

##############################################
# S3 ACCESS POLICY (FIX FOR YOUR ERROR)
##############################################

resource "aws_iam_role_policy" "kb_s3_policy" {
  name = "${var.knowledge_base_name}-s3-access"
  role = aws_iam_role.bedrock_kb_role.id

  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Effect   = "Allow",
        Action   = [
          "s3:ListBucket"
        ],
        Resource = var.s3_bucket_arn
      },
      {
        Effect   = "Allow",
        Action   = [
          "s3:GetObject"
        ],
        Resource = "${var.s3_bucket_arn}/*"
      }
    ]
  })
}

##############################################
# RDS Data API Access Policy
##############################################

resource "aws_iam_policy" "rds_data_api_policy" {
  name        = "${var.knowledge_base_name}-rds-data-api-policy"
  description = "IAM policy for RDS Data API access"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "rds-data:ExecuteStatement",
          "rds-data:BatchExecuteStatement",
          "rds-data:BeginTransaction",
          "rds-data:CommitTransaction",
          "rds-data:RollbackTransaction",
        ]
        Resource = var.aurora_arn
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = var.aurora_secret_arn
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "rds_data_api_policy_attachment" {
  policy_arn = aws_iam_policy.rds_data_api_policy.arn
  role       = aws_iam_role.bedrock_kb_role.name
}

##############################################
# GENERIC RDS ACCESS POLICY
##############################################

resource "aws_iam_policy" "bedrock_kb_rds_access" {
  name        = "${var.knowledge_base_name}-rds-access"
  description = "IAM policy for Bedrock Knowledge Base to access RDS"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "rds:DescribeDBClusters",
          "rds:DescribeDBInstances",
          "rds:ListTagsForResource",
          "secretsmanager:GetSecretValue",
          "secretsmanager:DescribeSecret"
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "rds_policy_attachment" {
  policy_arn = aws_iam_policy.bedrock_kb_rds_access.arn
  role       = aws_iam_role.bedrock_kb_role.name
}

##############################################
# DELAY (IAM propagation)
##############################################

resource "time_sleep" "wait_10_seconds" {
  depends_on      = [aws_iam_role_policy_attachment.bedrock_kb_policy]
  create_duration = "10s"
}

##############################################
# BEDROCK KNOWLEDGE BASE
##############################################

resource "aws_bedrockagent_knowledge_base" "main" {
  name     = var.knowledge_base_name
  role_arn = aws_iam_role.bedrock_kb_role.arn

  knowledge_base_configuration {
    type = "VECTOR"

    vector_knowledge_base_configuration {
      embedding_model_arn = "arn:aws:bedrock:${var.region}::foundation-model/amazon.titan-embed-text-v1"
    }
  }

  storage_configuration {
    type = "RDS"

    rds_configuration {
      credentials_secret_arn = var.aurora_secret_arn
      database_name          = var.aurora_db_name
      resource_arn           = var.aurora_arn
      table_name             = var.aurora_table_name

      field_mapping {
        primary_key_field = var.aurora_primary_key_field
        vector_field      = var.aurora_vector_field
        text_field        = var.aurora_text_field
        metadata_field    = var.aurora_metadata_field
      }
    }
  }

  depends_on = [
    time_sleep.wait_10_seconds,
    aws_iam_role_policy.kb_s3_policy
  ]
}

##############################################
# S3 DATA SOURCE
##############################################

resource "aws_bedrockagent_data_source" "s3_bedrock_bucket" {
  knowledge_base_id = aws_bedrockagent_knowledge_base.main.id
  name              = "s3_bedrock_bucket"

  data_source_configuration {
    type = "S3"
    s3_configuration {
      bucket_arn = var.s3_bucket_arn
    }
  }

  depends_on = [aws_bedrockagent_knowledge_base.main]
}
