import { tags } from '../services/api'
import { createListStore } from './createListStore'

export const useTagStore = createListStore(tags)
