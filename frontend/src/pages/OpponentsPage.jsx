import ListPage from '../components/ListPage'
import { useOpponentStore } from '../stores/opponentStore'

export default function OpponentsPage() {
  return <ListPage title="Opponents" singular="opponent" useStore={useOpponentStore} />
}
