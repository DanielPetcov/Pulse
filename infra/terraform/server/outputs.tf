output "public_ip" {
  value = aws_instance.server.public_ip
}

output "url" {
  value = "http://${aws_instance.server.public_ip}"
}

output "instance_id" {
  description = "GitHub Actions variable PULSE_INSTANCE_ID"
  value       = aws_instance.server.id
}

output "deploy_role_arn" {
  description = "GitHub Actions variable AWS_DEPLOY_ROLE_ARN"
  value       = aws_iam_role.github_deploy.arn
}
