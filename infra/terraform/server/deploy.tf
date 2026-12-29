# How GitHub Actions deploys: it proves its identity with a short-lived token
# (OIDC), so no AWS key is stored in GitHub, and it may do exactly one thing:
# run the document below on this server.

resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

# The pattern accepts only commit tags, so no other command can be passed in
resource "aws_ssm_document" "deploy" {
  name            = "pulse-deploy"
  document_type   = "Command"
  document_format = "JSON"
  content = jsonencode({
    schemaVersion = "2.2"
    description   = "Deploy one version of Pulse"
    parameters = {
      ImageTag = {
        type           = "String"
        description    = "Image tag, for example sha-1a2b3c4"
        allowedPattern = "^sha-[0-9a-f]{7}$"
      }
    }
    mainSteps = [{
      action = "aws:runShellScript"
      name   = "deploy"
      inputs = {
        timeoutSeconds = "300"
        runCommand     = ["/opt/pulse/scripts/deploy.sh {{ ImageTag }}"]
      }
    }]
  })
}

resource "aws_iam_role" "github_deploy" {
  name = "pulse-github-deploy"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = aws_iam_openid_connect_provider.github.arn }
      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          "token.actions.githubusercontent.com:sub" = var.github_oidc_subject
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "github_deploy" {
  name = "run-deploy"
  role = aws_iam_role.github_deploy.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "ssm:SendCommand"
        Resource = [aws_ssm_document.deploy.arn, aws_instance.server.arn]
      },
      {
        # Reading the result does not support limiting it to one resource
        Effect   = "Allow"
        Action   = "ssm:GetCommandInvocation"
        Resource = "*"
      },
    ]
  })
}
