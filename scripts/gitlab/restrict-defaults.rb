# Run with `sudo gitlab-rails runner /path/to/restrict-defaults.rb` before access.
settings = ApplicationSetting.current
settings.update!(
  signup_enabled: false,
  require_admin_approval_after_user_signup: true,
  default_project_visibility: Gitlab::VisibilityLevel::PRIVATE,
  default_group_visibility: Gitlab::VisibilityLevel::PRIVATE,
  default_snippet_visibility: Gitlab::VisibilityLevel::PRIVATE,
  restricted_visibility_levels: [Gitlab::VisibilityLevel::INTERNAL, Gitlab::VisibilityLevel::PUBLIC]
)
puts settings.reload.attributes.slice(
  'signup_enabled', 'require_admin_approval_after_user_signup',
  'default_project_visibility', 'default_group_visibility',
  'default_snippet_visibility', 'restricted_visibility_levels'
).to_json
