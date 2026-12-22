import type { ApiResponse } from './generated/models';

export interface FetchTableDataResult<T> {
    items: T[];
    totalItems: number;
    message?: string;
}

/**
 * Parses the raw readObjectDnsTableGet response into { items, totalItems }.
 * Use in generated query's select option: createReadObjectDnsTableGet(..., () => ({ query: { select: (res) => parseTableResponse(res, ...) } })).
 */
export function parseTableResponse<T = unknown>(
    response: { status: number; data?: ApiResponse },
    options?: { itemsPerPage?: number; currentPage?: number }
): FetchTableDataResult<T> {
    const apiResponse = response.data;
    if (!apiResponse?.success || apiResponse.data === undefined) {
        return { items: [], totalItems: 0 };
    }
    // List endpoints put the total in message as a bare integer (including "0").
    let extractedTotal: number | null = null;
    if (apiResponse.message != null && /^\d+$/.test(apiResponse.message.trim())) {
        extractedTotal = parseInt(apiResponse.message.trim(), 10);
    }
    const responseData = apiResponse.data as any;
    let items: T[] = [];
    if (Array.isArray(responseData)) {
        items = responseData;
    } else if (responseData?.items && Array.isArray(responseData.items)) {
        items = responseData.items;
    } else if (responseData?.data && Array.isArray(responseData.data)) {
        items = responseData.data;
    } else if (responseData && typeof responseData === 'object') {
        const keys = Object.keys(responseData);
        const arrayKey = keys.find((k) => Array.isArray(responseData[k]));
        if (arrayKey) items = responseData[arrayKey];
    }
    const { itemsPerPage = 12, currentPage = 1 } = options ?? {};
    // Use ?? so a real total of 0 is kept (|| treated 0 as missing → fake count of 1).
    const totalItems =
        extractedTotal ??
        responseData?.total ??
        responseData?.total_count ??
        responseData?.count ??
        (items.length >= itemsPerPage
            ? (currentPage + 1) * itemsPerPage
            : currentPage * itemsPerPage);
    return { items, totalItems, message: apiResponse.message };
}
