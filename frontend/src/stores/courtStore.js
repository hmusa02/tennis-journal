import { courts } from '../services/api'
import { createListStore } from './createListStore'

export const useCourtStore = createListStore(courts)
