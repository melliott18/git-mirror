# Run with gitlab-rails runner; no token output. GitLab's service notifies the
# runner queue as well as changing the record, so a resumed runner receives jobs.
p = Project.find(Integer(ENV.fetch('CSHELL_PROJECT_ID')))
abort 'Wrong project' unless p.full_path == 'github-mirrors/melliott18/cshell' && p.private?
r = p.runners.find_by!(description: 'cshell-homelab')
abort 'Wrong runner scope' unless r.project_type? && r.locked? && r.projects.pluck(:id) == [p.id]
value = ENV.fetch('CSHELL_PAUSED')
abort 'CSHELL_PAUSED must be true or false' unless %w[true false].include?(value)
result = Ci::Runners::UpdateRunnerService.new(User.find_by_username!('root'), r).execute(paused: value == 'true')
abort result.message.to_s unless result.success?
puts({runner_id: r.id, project_id: p.id, paused: !r.active?, tags: r.tag_list}.to_json)
