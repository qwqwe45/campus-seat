output "hosts" {
  description = "Private IPs for the operator's deployment script."
  value       = { for role, vm in cloudstack_instance.vm : role => vm.ip_address }
}
