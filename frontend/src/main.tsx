import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { LandingPage } from './landing/LandingPage'
import '@mantine/core/styles.css'
import { MantineProvider } from '@mantine/core'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <MantineProvider>
       <LandingPage />
    </MantineProvider>
   
  </StrictMode>,
)
