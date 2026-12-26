import { opponents } from '../services/api'
import { createListStore } from './createListStore'

export const useOpponentStore = createListStore(opponents)
