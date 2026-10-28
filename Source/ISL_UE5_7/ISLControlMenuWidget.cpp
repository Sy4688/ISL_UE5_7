// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLControlMenuWidget.h"

#include "Components/Button.h"

void UISLControlMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();

	Button_1->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleButton1Clicked);
	Button_2->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleButton2Clicked);
	Button_3->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleButton3Clicked);
	Button_4->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleButton4Clicked);
	Button_Vivian->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleVivianClicked);
	Button_Kioko->OnClicked.AddDynamic(this, &UISLControlMenuWidget::HandleKiokoClicked);
}

void UISLControlMenuWidget::HandleButton1Clicked()
{
	OnSignRequested.Broadcast(TEXT("1"));
}

void UISLControlMenuWidget::HandleButton2Clicked()
{
	OnSignRequested.Broadcast(TEXT("2"));
}

void UISLControlMenuWidget::HandleButton3Clicked()
{
	OnSignRequested.Broadcast(TEXT("3"));
}

void UISLControlMenuWidget::HandleButton4Clicked()
{
	OnSignRequested.Broadcast(TEXT("4"));
}

void UISLControlMenuWidget::HandleVivianClicked()
{
	OnAvatarRequested.Broadcast(TEXT("Vivian"));
}

void UISLControlMenuWidget::HandleKiokoClicked()
{
	OnAvatarRequested.Broadcast(TEXT("Kioko"));
}
