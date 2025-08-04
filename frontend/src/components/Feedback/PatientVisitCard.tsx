import { Box, HStack, Stack, Text, Badge } from "@chakra-ui/react"
import { format } from "date-fns"
import { FiCalendar, FiUser, FiCheck } from "react-icons/fi"
import { Button } from "@/components/ui/button"
import type { PatientVisitPublic } from "@/client"

interface PatientVisitCardProps {
  visit: PatientVisitPublic & {
    doctor?: { full_name?: string; email?: string }
    patient?: { full_name?: string; email?: string }
    has_feedback?: boolean
  }
  onSelectVisit?: () => void
  isSelected?: boolean
  showPatientInfo?: boolean
}

export function PatientVisitCard({ 
  visit, 
  onSelectVisit,
  isSelected = false,
  showPatientInfo = false
}: PatientVisitCardProps) {
  const visitDate = visit.visited_at ? new Date(visit.visited_at) : new Date()
  
  return (
    <Box 
      p={4} 
      borderWidth={isSelected ? 2 : 1}
      borderColor={isSelected ? "blue.500" : visit.has_feedback ? "gray.100" : "gray.200"}
      cursor={onSelectVisit && !visit.has_feedback ? "pointer" : "default"}
      onClick={visit.has_feedback ? undefined : onSelectVisit}
      _hover={onSelectVisit && !visit.has_feedback ? { borderColor: "blue.300" } : {}}
      borderRadius="md"
      bg={visit.has_feedback ? "gray.50" : "white"}
      opacity={visit.has_feedback ? 0.7 : 1}
    >
      <Stack gap={3}>
        <HStack justify="space-between" align="start">
          <Box>
            <HStack gap={2} color="gray.600" fontSize="sm">
              <FiCalendar />
              <Text>{format(visitDate, "PPP")}</Text>
              <Text>at {format(visitDate, "p")}</Text>
            </HStack>
          </Box>
          <HStack gap={2}>
            {visit.has_feedback && (
              <Badge colorScheme="green" gap={1}>
                <FiCheck />
                Feedback Submitted
              </Badge>
            )}
            {onSelectVisit && !visit.has_feedback && (
              <Button
                size="sm"
                variant={isSelected ? "solid" : "outline"}
                colorScheme={isSelected ? "blue" : "gray"}
              >
                {isSelected ? "Selected" : "Select"}
              </Button>
            )}
          </HStack>
        </HStack>

        <Stack gap={2}>
          {visit.doctor && (
            <HStack gap={2} fontSize="sm">
              <FiUser />
              <Text fontWeight="medium">Doctor:</Text>
              <Text>{visit.doctor.full_name || visit.doctor.email}</Text>
            </HStack>
          )}
          
          {showPatientInfo && visit.patient && (
            <HStack gap={2} fontSize="sm">
              <FiUser />
              <Text fontWeight="medium">Patient:</Text>
              <Text>{visit.patient.full_name || visit.patient.email}</Text>
            </HStack>
          )}
        </Stack>
      </Stack>
    </Box>
  )
}