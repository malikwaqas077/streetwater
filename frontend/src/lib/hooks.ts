import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { chancePaint, tint } from './water'
export const useStart = () => useQuery({ queryKey: ['start'], queryFn: api.start })
export const useResults = () => useQuery({ queryKey: ['results'], queryFn: api.results })
/** Water on the map. time: -1 for the whole afternoon, else the number of the picture. */
export const useWater = (forecast: string, limit: number, time: number, many: number) =>
  useQuery({ queryKey: ['water', forecast, time < 0 ? limit : 10, time, many], queryFn: () => tint(time < 0 ? `./api/map/${forecast}/${limit}.png` : `./api/time/${forecast}/${time}.png`, chancePaint(many)), enabled: many > 0, placeholderData: (old) => old })
