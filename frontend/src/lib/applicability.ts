export type ContractType = 'subcontract' | 'agency'
export type UploadState = 'disabled' | 'enabled' | 'notCovered'

export function getUploadState(contractType: ContractType | null, isBelowLimit: boolean): UploadState {
  

    if (contractType === null) return 'disabled'

    if (isBelowLimit) return 'notCovered'
  
    return 'enabled'

}