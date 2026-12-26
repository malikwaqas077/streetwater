import type { People } from '../api/client'
export const IDEAS: Record<People, string[]> = {
  resident: ['Is Newgate Street going to flood, and when?', 'How do I walk from Newcastle station to Haymarket station at 15:30?', 'I have stock in a basement on Percy Street. What should I do?'],
  wheelchair: ['I use a wheelchair. How do I get from Newcastle Medical Centre to Haymarket station at 15:30?', 'Can my carer drive from Jesmond station to Monument station at 16:00?', 'Will Brunswick Place flood before 16:00?'],
  operator: ['Which substations does the water reach?', 'Which schools are at risk before 15:30, when children go home?', 'How deep could it get outside John Dobson Street Substation?'],
  responder: ['Where is it worst?', 'Which care homes should we look at first?', 'Which streets get 30 cm of water before 15:30?'],
}
export const WHO: Record<People, string> = { resident: 'At home or out', wheelchair: 'Wheelchair user or carer', operator: 'Running a site or network', responder: 'Emergency planner' }
