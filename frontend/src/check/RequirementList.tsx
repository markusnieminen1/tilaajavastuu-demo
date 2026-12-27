import { Accordion, Badge, Group, Skeleton, Text } from '@mantine/core'
import { requirementNames, type Requirement, type RequirementStatus } from './checkResult'
import classes from './CheckView.module.css'

type RequirementListProps = {
  requirements: Requirement[]
}

export function RequirementList({ requirements }: RequirementListProps) {
  return (
    <Accordion multiple order={3}>
      {requirementNames.map((name) => {
        const requirement = requirements.find((checked) => checked.name === name)

        return (
          <Accordion.Item key={name} value={name}>
            <Accordion.Control disabled={!requirement} opacity={1}>
              <Group justify="space-between" wrap="nowrap" pr="md">
                {name}
                {requirement
                  ? <StatusLabel status={requirement.status} />
                  : <Skeleton w={80} h={12} />}
              </Group>
            </Accordion.Control>
            {requirement && <RequirementDetails requirement={requirement} />}
          </Accordion.Item>
        )
      })}
    </Accordion>
  )
}

function RequirementDetails({ requirement }: { requirement: Requirement }) {
  const { reason, section, sourceFile } = requirement

  return (
    <Accordion.Panel>
      <Text>{reason}</Text>
      <Text size="sm" c="gray.7">{section}</Text>
      {sourceFile && <Text size="sm" c="gray.7">Lähde: {sourceFile}</Text>}
    </Accordion.Panel>
  )
}

function StatusLabel({ status }: { status: RequirementStatus }) {
  switch (status) {
    case 'failed':
      return <Badge className={classes.fadeIn} variant="outline" color="dark" tt="none">Ei kunnossa</Badge>
    case 'missing':
      return <Badge className={classes.fadeIn} variant="outline" color="dark" tt="none">Puuttuu</Badge>
    case 'unclear':
      return <Badge className={classes.fadeIn} variant="outline" color="gray" tt="none">Tarkista käsin</Badge>
    case 'passed':
      return <Text className={classes.fadeIn} size="sm" c="gray.7">Kunnossa</Text>
  }
}
