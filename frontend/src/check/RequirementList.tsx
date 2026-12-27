import { Accordion, Box, Group, List, Skeleton, Text } from '@mantine/core'
import {
  requirementNames, type Requirement, type RequirementCheck, type RequirementStatus,
} from './checkResult'
import marks from '../marks.module.css'
import { StatusMark } from '../StatusMark'
import { statuses } from '../statuses'
import classes from './CheckView.module.css'

type RequirementListProps = {
  requirements: Requirement[]
}

export function RequirementList({ requirements }: RequirementListProps) {
  return (
    <Accordion multiple order={3} className={classes.requirements} classNames={{ content: classes.details }}>
      {requirementNames.map((name) => {
        const requirement = requirements.find((checked) => checked.name === name)
        const isNotChecked = requirement?.status === 'not_checked'

        return (
          <Accordion.Item key={name} value={name} className={marks.row} mod={{ status: requirement?.status }}>
            <Accordion.Control
              disabled={!requirement}
              opacity={1}
              icon={<StatusMark status={requirement?.status} />}
            >
              <Group justify="space-between" wrap="nowrap" pr="md">
                <Text size="lg" fw={isNotChecked ? 400 : 600} c={isNotChecked ? 'gray.7' : undefined}>
                  {name}
                </Text>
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
      <List listStyleType="none" spacing={0} styles={{ itemWrapper: { display: 'block' } }}>
        {checks.map((check) => (
          <List.Item key={check.label} className={classes.check}>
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
    <Group gap="sm" wrap="nowrap" align="flex-start" py="sm">
      <StatusMark status={status} />
      <Box flex={1}>
        <Group justify="space-between" align="flex-start" wrap="nowrap">
          <Text fw={600}>{label}</Text>
          <StatusLabel status={status} />
        </Group>
        <Text size="sm">{explanation}</Text>
        {section && <Text size="sm" c="gray.7">{section}</Text>}
      </Box>
    </Group>
  )
}

function StatusLabel({ status }: { status: RequirementStatus }) {
  const { word, color, weight } = statuses[status]

  return <Text className={classes.fadeIn} flex="none" size="sm" c={color} fw={weight}>{word}</Text>
}
