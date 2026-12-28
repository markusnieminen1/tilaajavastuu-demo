import { Box, Group } from '@mantine/core'
import { stepTitles } from './checkResult'
import classes from './CheckView.module.css'

type StepProgressProps = {
  completedSteps: number
}

export function StepProgress({ completedSteps }: StepProgressProps) {
  return (
    <Group
      grow
      gap={4}
      pt="xs"
      role="progressbar"
      aria-label="Tarkistuksen eteneminen"
      aria-valuenow={completedSteps}
      aria-valuemax={stepTitles.length}
    >
      {stepTitles.map((title, index) => (
        <Box
          key={title}
          className={classes.segment}
          mod={{ started: index <= completedSteps, active: index === completedSteps }}
        />
      ))}
    </Group>
  )
}
