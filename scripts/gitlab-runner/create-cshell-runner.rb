# Run with gitlab-rails runner. CSHELL_PROJECT_ID names the verified private mirror.
# Writes a mode-0600 token file in a git-owned mode-0700 staging directory.
# gitlab-rails drops to the git account; move the token to root storage afterward.
# Never prints the token or changes project CI.
project = Project.find(Integer(ENV.fetch('CSHELL_PROJECT_ID')))
abort 'Wrong project' unless project.full_path == 'github-mirrors/melliott18/cshell'
abort 'Project must be private' unless project.private?
directory = '/var/opt/gitlab/cshell-ci-private'
abort 'Prepare private writable staging directory first' unless File.directory?(directory) && File.writable?(directory)
runner = project.runners.find_by(description: 'cshell-homelab')
abort 'Unexpected project runner; inspect before retrying' if project.runners.where.not(id: runner&.id).exists?
if runner
  abort 'Existing runner is not paused/locked/project-scoped' unless !runner.active? && runner.locked? && runner.project_type?
else
result = Ci::Runners::CreateRunnerService.new(
  user: User.find_by_username!('root'),
  params: {
    runner_type: 'project_type', scope: project,
    description: 'cshell-homelab', tag_list: ['cshell-homelab'],
    run_untagged: false, locked: true, access_level: 'ref_protected',
    maximum_timeout: 5400, paused: true
  }
).execute
abort result.message.to_s unless result.success?
runner = result.payload.fetch(:runner)
end
File.open(File.join(directory, 'token'), File::WRONLY | File::CREAT | File::EXCL, 0600) do |file|
  file.write(runner.token)
end
puts({id: runner.id, project_id: project.id, paused: !runner.active?, tags: runner.tag_list}.to_json)
