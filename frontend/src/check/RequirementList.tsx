import { Accordion, Badge, Group, List, Skeleton, Text } from '@mantine/core'
import {
  requirementNames, type Requirement, type RequirementCheck, type RequirementStatus,
} from './checkResult'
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
                <Text c={requirement?.status === 'not_checked' ? 'gray.7' : undefined}>{name}</Text>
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
  const { status, reason, checks } = requirement
  const isExplainedByCheck = checks.some((check) => check.explanation === reason)

  return (
    <Accordion.Panel c={status === 'not_checked' ? 'gray.7' : undefined}>
      {status !== 'passed' && !isExplainedByCheck && <Text mb="md">{reason}</Text>}
      <List listStyleType="none" spacing="md" styles={{ itemWrapper: { display: 'block' } }}>
        {checks.map((check) => (
          <List.Item key={check.label}>
            <CheckDetails check={check} />
          </List.Item>
        ))}
      </List>
    </Accordion.Panel>
  )
}

function CheckDetails({ check }: { check: RequirementCheck }) {
  const { label, status, explanation, section } = check

  return (
    <>
      <Group justify="space-between" align="flex-start" wrap="nowrap">
        <Text fw={600}>{label}</Text>
        <StatusLabel status={status} />
      </Group>
      <Text size="sm">{explanation}</Text>
      {section && <Text size="sm" c="gray.7">{section}</Text>}
    </>
  )
}

function StatusLabel({ status }: { status: RequirementStatus }) {
  switch (status) {
    case 'failed':
      return <Badge flex="none" className={classes.fadeIn} variant="outline" color="dark" tt="none">Ei kunnossa</Badge>
    case 'not_checked':
      return <Text className={classes.fadeIn} size="sm" c="gray.7" fs="italic">Ei tarkistettu</Text>
    case 'unclear':
      return <Badge flex="none" className={classes.fadeIn} variant="outline" color="gray" tt="none">Tarkista käsin</Badge>
    case 'passed':
      return <Text className={classes.fadeIn} size="sm" c="gray.7">Kunnossa</Text>
  }
}
