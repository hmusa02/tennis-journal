import { matches } from '../services/api'
import { createListStore } from './createListStore'

export const useMatchStore = createListStore(matches)
