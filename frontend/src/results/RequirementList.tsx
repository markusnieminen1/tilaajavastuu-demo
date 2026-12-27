import { Accordion, Badge, Group, Text } from '@mantine/core'
import { sortProblemsFirst, type Requirement, type RequirementStatus } from '../check/checkResult'

type RequirementListProps = {
  requirements: Requirement[]
}

export function RequirementList({ requirements }: RequirementListProps) {
  return (
    <Accordion multiple order={3}>
      {sortProblemsFirst(requirements).map(({ name, status, reason, section, sourceFile }) => (
        <Accordion.Item key={name} value={name}>
          <Accordion.Control>
            <Group justify="space-between" wrap="nowrap" pr="md">
              {name}
              <StatusLabel status={status} />
            </Group>
          </Accordion.Control>
          <Accordion.Panel>
            <Text>{reason}</Text>
            <Text size="sm" c="gray.7">{section}</Text>
            {sourceFile && <Text size="sm" c="gray.7">Lähde: {sourceFile}</Text>}
          </Accordion.Panel>
        </Accordion.Item>
      ))}
    </Accordion>
  )
}

function StatusLabel({ status }: { status: RequirementStatus }) {
  switch (status) {
    case 'failed':
      return <Badge variant="outline" color="dark" tt="none">Ei kunnossa</Badge>
    case 'missing':
      return <Badge variant="outline" color="dark" tt="none">Puuttuu</Badge>
    case 'unclear':
      return <Badge variant="outline" color="gray" tt="none">Tarkista käsin</Badge>
    case 'passed':
      return <Text size="sm" c="gray.7">Kunnossa</Text>
  }
}
