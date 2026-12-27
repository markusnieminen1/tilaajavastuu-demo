import { Checkbox, Container, Grid, Radio, Stack, Title } from '@mantine/core'

export function LandingPage() {
  return (
    <Container size="md" py="xl">
      <Title order={1} mb="xl">Tilaajavastuu-demo</Title>
      <Grid gap="xl">
        <Grid.Col span={{ base: 12, sm: 6 }}>
          <Stack>
            <Radio label="Alihankinta" />
            <Radio label="Vuokratyö" />
            <Checkbox label="Sopimuksen arvo on alle 9 000 € (alv 0 %)" />
          </Stack>
        </Grid.Col>
        <Grid.Col span={{ base: 12, sm: 6 }}>{/* upload, next */}</Grid.Col>
      </Grid>
    </Container>
  )
}