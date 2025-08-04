import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type SurveyCampaignCreate, SurveysService, HospitalsService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  Button,
  DialogActionTrigger,
  DialogTitle,
  Input,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useState } from "react"
import { FaPlus } from "react-icons/fa"
import { Checkbox } from "../ui/checkbox"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "../ui/dialog"
import { Field } from "../ui/field"
import useAuth from "@/hooks/useAuth"

const AddCampaign = () => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const { user } = useAuth()
  
  // Fetch hospitals
  const { data: hospitals, isLoading: isLoadingHospitals } = useQuery({
    queryKey: ["hospitals"],
    queryFn: () => HospitalsService.readHospitals({ limit: 100 }),
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isValid, isSubmitting },
  } = useForm<SurveyCampaignCreate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: "",
      is_active: true,
      hospital_id: undefined,
    },
  })

  const mutation = useMutation({
    mutationFn: (data: SurveyCampaignCreate) =>
      SurveysService.createCampaign({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("Campaign created successfully.")
      reset()
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["campaigns"] })
    },
  })

  const onSubmit: SubmitHandler<SurveyCampaignCreate> = (data) => {
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button colorScheme="blue">
          <FaPlus fontSize="16px" />
          Create Campaign
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Create Campaign</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>
              Create a new feedback campaign for your hospital.
            </Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.name}
                errorText={errors.name?.message}
                label="Campaign Name"
              >
                <Input
                  id="name"
                  {...register("name", {
                    required: "Campaign name is required",
                    minLength: {
                      value: 2,
                      message: "Campaign name must be at least 2 characters",
                    },
                    maxLength: {
                      value: 255,
                      message: "Campaign name must be less than 255 characters",
                    },
                  })}
                  placeholder="Enter campaign name"
                  type="text"
                />
              </Field>

              {user?.is_superuser && (
                <Field
                  required
                  invalid={!!errors.hospital_id}
                  errorText={errors.hospital_id?.message}
                  label="Hospital"
                >
                  <select
                    {...register("hospital_id", {
                      required: "Hospital is required",
                    })}
                    disabled={isLoadingHospitals}
                    style={{
                      width: "100%",
                      padding: "0.5rem",
                      borderRadius: "0.375rem",
                      border: "1px solid #e2e8f0",
                      backgroundColor: "white",
                      fontSize: "1rem",
                    }}
                  >
                    <option value="">Select a hospital</option>
                    {hospitals?.map((hospital) => (
                      <option key={hospital.id} value={hospital.id}>
                        {hospital.name}
                      </option>
                    ))}
                  </select>
                </Field>
              )}

              <Field colorPalette="teal">
                <Checkbox
                  {...register("is_active")}
                  defaultChecked={true}
                >
                  Active Campaign
                </Checkbox>
              </Field>
            </VStack>
          </DialogBody>

          <DialogFooter gap={2}>
            <DialogActionTrigger asChild>
              <Button
                variant="subtle"
                colorPalette="gray"
                disabled={isSubmitting}
              >
                Cancel
              </Button>
            </DialogActionTrigger>
            <Button
              variant="solid"
              type="submit"
              disabled={!isValid}
              loading={isSubmitting}
            >
              Create Campaign
            </Button>
          </DialogFooter>
        </form>
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default AddCampaign